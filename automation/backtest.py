"""Comparing weekly delivery alert rules using historical data."""

import pandas as pd

from scripts.analysis import calculate, lane_alerts, weekly_deliveries
from scripts.data import ORDERS_FILE, ROOT


def backtest(result):

    rows = []

    weeks = pd.date_range(
        "2017-11-06", "2018-08-20", freq="W-MON"
    )

    for week in weeks:

        date = str(week.date())

        weekly = weekly_deliveries(result, date)
        lanes = weekly["by_lane"]

        # Previous rule: at least 50 orders and twice the benchmark rate.
        old_flags = lanes.loc[
            (lanes["orders"] >= 50)
            & (lanes["multiple"] >= 2)
        ]

        # Revised escalation rule.
        new_alerts = lane_alerts(result, date)

        rows.append({
            "week": date,
            "old_flags": len(old_flags),
            "new_alerts": len(new_alerts),
            "new_lanes": "; ".join(new_alerts["lane"])
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":

    orders = pd.read_csv(ORDERS_FILE)
    result = calculate(orders)

    table = backtest(result)

    table.to_csv(
        ROOT / "analysis/weekly_alert_backtest.csv",
        index=False
    )

    print(table.loc[table["new_alerts"] > 0].to_string(index=False))

    print("\nBacktest Summary")
    print("Weeks evaluated:", len(table))
    print("Weeks flagged by old rule:", (table["old_flags"] > 0).sum())
    print("Weeks flagged by new rule:", (table["new_alerts"] > 0).sum())


