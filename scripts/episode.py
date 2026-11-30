"""Analyze delivery delay periods and distance-based performance."""

import pandas as pd


def delivery_statistics(orders):

    actual_duration = orders["delivered_at"] - orders["purchase_at"]
    promised_duration = orders["promised_at"] - orders["purchase_at"]

    actual_days = actual_duration.dt.total_seconds() / 86400
    promised_days = promised_duration.dt.total_seconds() / 86400

    return {
        "orders": len(orders),
        "late": int(orders["late"].sum()),
        "rate": float(orders["late"].mean()),
        "actual_days": float(actual_days.mean()),
        "promise_days": float(promised_days.mean()),
        "late_gmv": float(orders["late_gmv"].sum())
    }


def describe_episode(result):

    priority_lane = result["priority"]["lane"]
    baseline = result["baseline"]

    monthly = result["lane_monthly"]

    monthly = monthly.loc[
        monthly["lane"] == priority_lane
    ].sort_values("month")

    # Select months with sufficient orders and high late rates
    high = monthly.loc[
        (monthly["orders"] >= 30)
        & (monthly["late_rate"] >= 2 * baseline)
    ].copy()

    if high.empty:
        return None

    # Group consecutive high-delay months
    months = pd.PeriodIndex(high["month"], freq="M")

    month_numbers = pd.Series(months.asi8, index=high.index)

    high["episode"] = month_numbers.diff().ne(1).cumsum()

    # Select the period with the most excess late orders
    episode_totals = high.groupby("episode")["excess_late"].sum()

    selected_episode = episode_totals.idxmax()

    chosen = high.loc[high["episode"] == selected_episode]

    start = chosen["month"].min()
    end = chosen["month"].max()

    # Select assessed single-seller orders on the priority lane
    orders = result["orders"]

    order_lanes = (
        orders["seller_state"] + " → " + orders["customer_state"]
    )

    focus = orders.loc[
        orders["assessed"]
        & (orders["seller_count"] == 1)
        & (order_lanes == priority_lane)
    ]

    # Compare performance during and outside the delay period
    episode_mask = focus["month"].between(start, end)

    during = focus.loc[episode_mask]
    outside = focus.loc[~episode_mask]

    if outside.empty:
        return None

    during_stats = delivery_statistics(during)
    outside_stats = delivery_statistics(outside)

    # Estimate excess late orders using the outside-period rate
    expected_late = during_stats["orders"] * outside_stats["rate"]

    scenario_excess = during_stats["late"] - expected_late

    # Calculate the episode's contribution to total lane excess
    benchmark_excess = (
        during_stats["late"] - during_stats["orders"] * baseline
    )

    lane_excess = result["priority"]["excess_late"]

    episode_share = (
        benchmark_excess / lane_excess
        if lane_excess > 0 else None
    )

    # Check whether late orders are concentrated among a few sellers
    seller_late_counts = focus.loc[
        focus["late"], "seller_id"
    ].value_counts()

    return {
        "start": start,
        "end": end,
        "during": during_stats,
        "outside": outside_stats,
        "scenario_excess": scenario_excess,
        "episode_share": episode_share,
        "top5_late": int(seller_late_counts.head(5).sum()),
        "seller_count": int(focus["seller_id"].nunique())
    }


def distance_comparison(result):

    orders = result["orders"]

    if "distance_km" not in orders.columns:
        return None

    # Select orders with one known shipping origin
    rows = orders.loc[
        orders["assessed"]
        & (orders["seller_count"] == 1)
        & orders["seller_state"].notna()
        & orders["customer_state"].notna()
        & (orders["seller_state"] != "Unknown")
    ].copy()

    rows["lane"] = (
        rows["seller_state"] + " → " + rows["customer_state"]
    )

    # Group orders into comparable distance ranges
    distance_bins = [
        0, 100, 250, 500, 750,
        1000, 1500, 2000, 3000, float("inf")
    ]

    rows["band"] = pd.cut(
        rows["distance_km"],
        bins=distance_bins,
        include_lowest=True
    )

    priority_lane = result["priority"]["lane"]

    focus = rows.loc[rows["lane"] == priority_lane].copy()

    comparison = rows.loc[rows["lane"] != priority_lane]

    # Calculate the late rate of other lanes in each distance band
    band_rates = comparison.groupby(
        "band", observed=True
    )["late"].mean()

    focus["expected"] = focus["band"].map(band_rates).astype(float)

    # Exclude orders without a comparable distance benchmark
    matched = focus.dropna(subset=["expected"])

    actual_late = int(matched["late"].sum())
    expected_late = float(matched["expected"].sum())

    unadjusted_expected = len(matched) * result["baseline"]

    return {
        "orders": len(matched),
        "excluded": len(focus) - len(matched),
        "late": actual_late,
        "expected": expected_late,
        "excess": actual_late - expected_late,
        "unadjusted_matched": actual_late - unadjusted_expected
    }

