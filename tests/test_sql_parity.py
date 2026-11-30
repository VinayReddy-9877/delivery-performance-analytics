"""Comparing Python and PostgreSQL analysis results."""

import os

import pandas as pd
import pytest
import psycopg

from scripts.analysis import calculate
from scripts.data import ROOT, read_tables
from scripts.db import install_database


@pytest.mark.skipif(
    not os.getenv("RUN_DB_TESTS"),
    reason="PostgreSQL testing is not enabled"
)
def test_postgresql_matches_python_on_business_grains():

    orders, items = read_tables()
    expected = calculate(orders)

    install_database(orders, items)

    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:

        def query_file(name):
            file = ROOT / "sql/04_analysis" / name
            return connection.execute(
                file.read_text(encoding="utf-8")
            ).fetchall()

        # 1. Order count and GMV reconciliation

        query = """
            SELECT
                COUNT(*),
                SUM(is_late),
                SUM(gmv),
                SUM(gmv - item_gmv)
            FROM analytics.fact_orders;
        """

        count, late, gmv, difference = connection.execute(query).fetchone()

        kpis = expected["kpis"]

        assert count == kpis["total_orders"]
        assert late == kpis["late_orders"]
        assert float(gmv) == pytest.approx(kpis["gmv_brl"], abs=0.01)
        assert float(difference) == pytest.approx(0, abs=0.01)

        # 2. Delivery performance by state

        states = query_file("02_late_value_by_state.sql")

        sql_states = {row[0]: row for row in states}
        python_states = expected["states"].set_index("customer_state")

        for state in ["RJ", "AL", "SP"]:
            assert sql_states[state][1] == python_states.loc[state, "orders"]
            assert sql_states[state][2] == python_states.loc[state, "late_orders"]

        # 3. Monthly performance of the priority lane

        lanes = query_file("09_lane_excess_by_month.sql")

        march = next(
            row for row in lanes
            if row[0] == "SP"
            and row[1] == "RJ"
            and str(row[2]) == "2018-03-01"
        )

        monthly = expected["lane_monthly"]

        match = monthly.loc[
            (monthly["lane"] == "SP → RJ")
            & (monthly["month"] == "2018-03")
        ].iloc[0]

        assert march[3] == match["orders"]
        assert march[4] == match["late_orders"]
        assert float(march[5]) == pytest.approx(
            match["late_gmv_brl"], abs=0.01
        )

        # 4. Rolling 30-day seller performance

        records = query_file("05_seller_rolling_30d.sql")

        seller, day, _, total_30d, late_30d, _ = max(
            records, key=lambda row: (row[3], str(row[0]))
        )

        seller_orders = items.loc[
            items["seller_id"] == seller, "order_id"
        ].drop_duplicates()

        sample = expected["orders"]

        sample = sample.loc[
            sample["order_id"].isin(seller_orders)
        ]

        dates = sample["delivered_at"].dt.normalize()

        end = pd.Timestamp(day)
        start = end - pd.Timedelta(days=29)

        window = sample.loc[
            dates.between(start, end) & sample["assessed"]
        ]

        assert total_30d == len(window)
        assert late_30d == int(window["late"].sum())

        # 5. Overall delivery KPIs

        sql_kpis = query_file("10_delivery_kpis.sql")[0]

        assert sql_kpis[0] == kpis["total_orders"]
        assert sql_kpis[1] == kpis["assessed_orders"]
        assert sql_kpis[3] == kpis["late_orders"]
        assert float(sql_kpis[5]) == pytest.approx(
            kpis["late_rate"] * 100, abs=0.01
        )

        # 6. Delay episode

        episodes = query_file("11_lane_delay_episode.sql")

        during = next(
            row for row in episodes if row[4] == "During episode"
        )

        episode = expected["episode"]

        assert str(during[2])[:7] == episode["start"]
        assert str(during[3])[:7] == episode["end"]
        assert during[5] == episode["during"]["orders"]
        assert during[6] == episode["during"]["late"]
        assert float(during[11]) == pytest.approx(
            episode["scenario_excess"], abs=0.1
        )

        # 7. Distance-adjusted benchmark

        distance = query_file("12_distance_adjusted_benchmark.sql")[0]

        assert distance[3] == expected["distance"]["orders"]
        assert float(distance[7]) == pytest.approx(
            expected["distance"]["excess"], abs=0.02
        )

        # 8. Seller concentration

        sellers = query_file("13_seller_concentration.sql")

        top5_late = sum(row[3] for row in sellers[:5])

        assert top5_late == episode["top5_late"]


