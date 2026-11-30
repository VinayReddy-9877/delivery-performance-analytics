"""Checking delivery KPIs, benchmarks and alert calculations."""

import pandas as pd
import pytest

from scripts.analysis import calculate, lane_alerts, wilson_interval
from scripts.data import read_tables, check_data

@pytest.fixture(scope="module")
def dataset():
    orders, items = read_tables()
    check_data(orders, items)
    return orders, items

@pytest.fixture(scope="module")
def report(dataset):
    orders, _ = dataset
    return calculate(orders)

def test_known_source_counts(dataset):
    orders, items = dataset

    assert len(orders) == 96_478
    assert len(items) >= 100_000

def test_reconciliation_exact(dataset):
    audit = check_data(*dataset)

    assert audit["gmv_difference_brl"] == 0.0

def test_assessed_and_late_counts(report):
    kpis = report["kpis"]

    assert kpis["assessed_orders"] == 96_470
    assert kpis["late_orders"] == 6_534

def test_late_value(report):
    assert report["kpis"]["late_gmv_brl"] == pytest.approx(
        985_924.34, abs=0.01
    )

def test_sp_rj_is_highest_excess_lane(report):
    lane = report["priority"]

    assert lane["lane"] == "SP → RJ"
    assert lane["orders"] == 8048
    assert lane["late_orders"] == 1147
    assert 779 < lane["excess_late"] < 781

def test_rj_carries_more_volume_than_al(report):
    states = report["states"].set_index("customer_state")

    assert states.loc["RJ", "late_orders"] == 1495
    assert states.loc["AL", "late_orders"] == 85
    assert states.loc["AL", "orders"] == 397

def test_same_state_benchmark(report):
    assert report["baseline"] == pytest.approx(
        0.04556873, abs=0.000001
    )

def test_monthly_lane_spike(report):
    monthly = report["lane_monthly"]

    march = monthly.loc[
        (monthly["lane"] == "SP → RJ")
        & (monthly["month"] == "2018-03")
    ].iloc[0]

    assert march["orders"] == 582
    assert march["late_orders"] == 247
    assert 0.42 < march["late_rate"] < 0.43

def test_top_five_excess(report):
    excess = report["lanes"].head(5)["excess_late"].sum()

    assert 1290 < excess < 1300

def test_unassessed_not_counted_as_on_time(report):
    assert report["kpis"]["unassessed_in_extract"] == 8

def test_state_confidence_interval(report):
    states = report["states"].set_index("customer_state")
    al = states.loc["AL"]

    low, high = wilson_interval(85, 397)

    assert low < 85 / 397 < high
    assert al["ci_low"] == pytest.approx(low)

def test_weekly_alerts_require_substantial_volume(report):
    alerts = lane_alerts(report, "2018-03-12")

    assert not alerts.empty
    assert (alerts["orders"] >= 50).all()
    assert (alerts["multiple"] >= 2).all()

def test_empty_week_has_no_alert(report):
    alerts = lane_alerts(report, "2020-01-06")

    assert alerts.empty

