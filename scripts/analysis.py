"""Calculate delivery KPIs, shipping lane performance and weekly alerts."""

import pandas as pd

from .episode import describe_episode, distance_comparison


def wilson_interval(successes, total, z=1.96):
    if total == 0:
        return 0.0, 0.0

    rate = successes / total
    denominator = 1 + z**2 / total
    center = (rate + z**2 / (2 * total)) / denominator

    variance = rate * (1 - rate) / total + z**2 / (4 * total**2)
    margin = z * variance**0.5 / denominator

    return center - margin, center + margin


def delivery_summary(orders, group_columns):
    summary = orders.groupby(group_columns, as_index=False).agg(
        orders=("order_id", "count"),
        late_orders=("late", "sum"),
        late_gmv_brl=("late_gmv", "sum")
    )

    summary["late_rate"] = summary["late_orders"] / summary["orders"]

    return summary


def lane_orders(orders):
    # Include orders with one known seller origin.
    routes = orders.loc[
        orders["assessed"]
        & orders["seller_count"].eq(1)
        & orders["seller_state"].notna()
        & orders["seller_state"].ne("Unknown")
        & orders["customer_state"].notna()
    ].copy()

    routes["lane"] = (
        routes["seller_state"] + " → " + routes["customer_state"]
    )

    return routes


def calculate(orders):
    df = orders.copy()

    # Convert date columns
    df["purchase_at"] = pd.to_datetime(
        df["order_purchase_timestamp"], format="mixed"
    )

    df["delivered_at"] = pd.to_datetime(
        df["order_delivered_customer_date"],
        format="mixed",
        errors="coerce"
    )

    df["promised_at"] = pd.to_datetime(
        df["order_estimated_delivery_date"],
        format="mixed",
        errors="coerce"
    )

    # Identify orders with valid delivery and promised dates
    df["assessed"] = (
        df["delivered_at"].notna()
        & df["promised_at"].notna()
    )

    delivery_date = df["delivered_at"].dt.normalize()
    promised_date = df["promised_at"].dt.normalize()

    # Delivery on the promised date is considered on time.
    df["late"] = df["assessed"] & (delivery_date > promised_date)

    df["late_gmv"] = df["gmv"].where(df["late"], 0.0)
    df["month"] = df["purchase_at"].dt.to_period("M").astype(str)

    assessed = df.loc[df["assessed"]].copy()

    # Overall delivery KPIs
    total_orders = len(df)
    assessed_orders = len(assessed)
    late_orders = int(assessed["late"].sum())

    kpis = {
        "total_orders": total_orders,
        "assessed_orders": assessed_orders,
        "late_orders": late_orders,
        "late_rate": late_orders / max(1, assessed_orders),
        "gmv_brl": round(float(df["gmv"].sum()), 2),
        "late_gmv_brl": round(float(df["late_gmv"].sum()), 2),
        "unassessed_in_extract": total_orders - assessed_orders
    }

    # Monthly delivery performance
    monthly = delivery_summary(assessed, ["month"])

    # Customer state performance
    states = delivery_summary(assessed, ["customer_state"])

    states["share_of_all_late"] = (
        states["late_orders"] / max(1, late_orders)
    )

    intervals = [
        wilson_interval(late, total)
        for late, total in zip(states["late_orders"], states["orders"])
    ]

    states[["ci_low", "ci_high"]] = pd.DataFrame(
        intervals,
        index=states.index,
        columns=["ci_low", "ci_high"]
    )

    states = states.sort_values(
        "late_orders", ascending=False
    ).reset_index(drop=True)

    # Compare same-state and cross-state deliveries
    routes = lane_orders(df)

    same_state = routes["seller_state"].eq(routes["customer_state"])

    same = routes.loc[same_state]
    cross = routes.loc[~same_state]

    baseline = float(same["late"].mean())

    # Shipping lane performance
    lanes = routes.groupby(
        ["seller_state", "customer_state", "lane"],
        as_index=False
    ).agg(
        orders=("order_id", "count"),
        late_orders=("late", "sum"),
        gmv_brl=("gmv", "sum"),
        late_gmv_brl=("late_gmv", "sum")
    )

    lanes["late_rate"] = lanes["late_orders"] / lanes["orders"]
    lanes["benchmark_late"] = lanes["orders"] * baseline

    lanes["excess_late"] = (
        lanes["late_orders"] - lanes["benchmark_late"]
    )

    lanes["share_of_all_late"] = (
        lanes["late_orders"] / max(1, late_orders)
    )

    lanes = lanes.sort_values(
        "excess_late", ascending=False
    ).reset_index(drop=True)

    # Rank routes by excess late orders rather than late rate alone.
    priority = lanes.iloc[0].to_dict()

    other_cross = cross.loc[cross["lane"].ne(priority["lane"])]

    comparison_rates = {
        "same_state": baseline,
        "all_cross_state": float(cross["late"].mean()),
        "other_cross_state_excluding_priority": float(
            other_cross["late"].mean()
        )
    }

    # Monthly shipping lane performance
    lane_monthly = delivery_summary(routes, ["month", "lane"])
    lane_monthly["baseline_rate"] = baseline

    lane_monthly["excess_late"] = (
        lane_monthly["late_orders"]
        - lane_monthly["orders"] * baseline
    )

    result = {
        "orders": df,
        "kpis": kpis,
        "monthly": monthly,
        "states": states,
        "lanes": lanes,
        "lane_monthly": lane_monthly,
        "baseline": baseline,
        "comparison_rates": comparison_rates,
        "priority": priority
    }

    result["episode"] = describe_episode(result)
    result["distance"] = distance_comparison(result)

    return result


def weekly_deliveries(result, week, focus_lane=None):
    if week is None:
        return None

    start = pd.Timestamp(week)
    end = start + pd.Timedelta(days=7)

    routes = lane_orders(result["orders"])

    # Select deliveries completed during the reporting week.
    current = routes.loc[
        (routes["delivered_at"] >= start)
        & (routes["delivered_at"] < end)
    ]

    # Use earlier completed deliveries to calculate the benchmark.
    history = routes.loc[routes["delivered_at"] < start]

    same_history = history.loc[
        history["seller_state"].eq(history["customer_state"])
    ]

    baseline = (
        float(same_history["late"].mean())
        if len(same_history) >= 100 else None
    )

    by_lane = current.groupby("lane", as_index=False).agg(
        orders=("order_id", "size"),
        late_orders=("late", "sum")
    )

    by_lane["late_rate"] = by_lane["late_orders"] / by_lane["orders"]
    by_lane["baseline"] = baseline

    by_lane["multiple"] = (
        by_lane["late_rate"] / baseline
        if baseline else float("nan")
    )

    by_lane = by_lane.sort_values(
        ["late_orders", "orders"],
        ascending=False
    )

    # Use the selected route or the route with the most late orders.
    if focus_lane is None and not by_lane.empty:
        focus_lane = by_lane.iloc[0]["lane"]

    past = routes.loc[
        (routes["delivered_at"] < end)
        & routes["lane"].eq(focus_lane)
    ].copy()

    past["delivery_week"] = (
        past["delivered_at"].dt.to_period("W-SUN").dt.start_time
    )

    trend = past.groupby("delivery_week", as_index=False).agg(
        orders=("order_id", "size"),
        late_orders=("late", "sum")
    )

    trend["late_rate"] = trend["late_orders"] / trend["orders"]

    # Retain the last 12 observed delivery weeks.
    trend = trend.loc[
        trend["delivery_week"] <= start
    ].tail(12).copy()

    return {
        "week_start": str(start.date()),
        "week_end_exclusive": str(end.date()),
        "orders": len(current),
        "late_orders": int(current["late"].sum()),
        "late_rate": float(current["late"].mean()) if len(current) else None,
        "baseline": baseline,
        "by_lane": by_lane,
        "trend": trend,
        "focus_lane": focus_lane
    }


def lane_alerts(result, week, min_orders=50, multiple=2.0, min_late=15):
    columns = [
        "week", "lane", "orders", "late_orders",
        "late_rate", "baseline", "multiple"
    ]

    if week is None:
        return pd.DataFrame(columns=columns)

    def qualifying(start):
        report = weekly_deliveries(result, str(start.date()))
        rows = report["by_lane"]

        if not report["baseline"]:
            return rows.iloc[:0]

        cross_state = rows["lane"].str[:2] != rows["lane"].str[-2:]

        return rows.loc[
            cross_state
            & (rows["orders"] >= min_orders)
            & (rows["late_orders"] >= min_late)
            & (rows["multiple"] >= multiple)
        ].copy()

    start = pd.Timestamp(week)

    current = qualifying(start)
    previous = qualifying(start - pd.Timedelta(days=7))
    earlier = qualifying(start - pd.Timedelta(days=14))

    # Issue an alert on the second consecutive qualifying week.
    alerts = current.loc[
        current["lane"].isin(previous["lane"])
        & ~current["lane"].isin(earlier["lane"])
    ].copy()

    alerts.insert(0, "week", str(start.date()))

    return alerts[columns].sort_values(
        "late_orders", ascending=False
    )

