"""Save delivery analysis results and reports."""

import json
from pathlib import Path

import pandas as pd

from .analysis import calculate, lane_alerts, weekly_deliveries
from .charts import save_charts
from .excel import write_excel
from .memo import write_memo
from .report_html import build_html


RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def delivery_details(result):
    """Summarise sellers, handoff times and reviews for the report."""
    orders = result["orders"]
    priority = result["priority"]
    episode = result["episode"]
    assessed = orders.loc[orders["assessed"]]
    origin, destination = priority["lane"].split(" \u2192 ")
    focus = assessed.loc[
        assessed["seller_count"].eq(1)
        & assessed["seller_state"].eq(origin)
        & assessed["customer_state"].eq(destination)
    ]

    sellers = focus.groupby("seller_id", as_index=False).agg(
        orders=("order_id", "size"), late_orders=("late", "sum")
    ).sort_values(["late_orders", "seller_id"], ascending=[False, True])
    top5 = sellers.head(5)
    details = {"sellers": {
        "seller_count": len(sellers),
        "top5_orders": int(top5["orders"].sum()),
        "top5_late": int(top5["late_orders"].sum()),
    }}

    raw_orders = RAW_DIR / "olist_orders_dataset.csv"
    if episode and raw_orders.exists():
        carrier = pd.read_csv(raw_orders, usecols=[
            "order_id", "order_delivered_carrier_date"
        ])
        carrier["carrier_at"] = pd.to_datetime(
            carrier.pop("order_delivered_carrier_date"), errors="coerce"
        )
        timeline = focus.merge(carrier, on="order_id", how="left", validate="one_to_one")
        during = timeline["month"].between(episode["start"], episode["end"])
        valid = timeline["carrier_at"].between(
            timeline["purchase_at"], timeline["delivered_at"]
        )
        rows = []
        for period, mask in [("During", during), ("Outside", ~during)]:
            group = timeline.loc[mask & valid]
            count = int(mask.sum())
            handling = (group["carrier_at"] - group["purchase_at"]).dt.total_seconds() / 86400
            transit = (group["delivered_at"] - group["carrier_at"]).dt.total_seconds() / 86400
            rows.append({
                "lane": priority["lane"],
                "episode_start": episode["start"],
                "episode_end": episode["end"],
                "period": period,
                "assessed_orders": count,
                "valid_timeline_orders": len(group),
                "coverage_pct": 100 * len(group) / count if count else None,
                "avg_purchase_to_handoff_days": handling.mean(),
                "avg_carrier_to_customer_days": transit.mean(),
                "avg_actual_days": (handling + transit).mean(),
            })
        details["carrier_handoff"] = pd.DataFrame(rows)

    raw_reviews = RAW_DIR / "olist_order_reviews_dataset.csv"
    if raw_reviews.exists():
        reviews = pd.read_csv(raw_reviews, usecols=["order_id", "review_score"])
        reviews = reviews.loc[reviews["review_score"].between(1, 5)]
        reviews = reviews.groupby("order_id", as_index=False)["review_score"].mean()
        scores = assessed.merge(reviews, on="order_id", how="left", validate="one_to_one")
        days = (scores["delivered_at"].dt.normalize()
                - scores["promised_at"].dt.normalize()).dt.days
        groups = [
            ("On time or early", days.le(0)),
            ("1-3 days late", days.between(1, 3)),
            ("4-9 days late", days.between(4, 9)),
            ("10+ days late", days.ge(10)),
            ("All late", days.gt(0)),
        ]
        rows = []
        for label, mask in groups:
            group = scores.loc[mask, "review_score"]
            rows.append({
                "delay_group": label,
                "assessed_orders": len(group),
                "reviewed_orders": int(group.count()),
                "review_coverage_pct": 100 * group.count() / len(group) if len(group) else None,
                "avg_review_score": group.mean(),
            })
        details["review_scores_by_delay"] = pd.DataFrame(rows)

    return details


def write_reports(orders, items, directory, week=None):
    directory.mkdir(parents=True, exist_ok=False)

    tables = directory / "tables"
    tables.mkdir()

    result = calculate(orders)
    alerts = lane_alerts(result, week)

    # Show the alerted route with the most late orders.
    focus_lane = alerts.iloc[0]["lane"] if not alerts.empty else None

    weekly = weekly_deliveries(result, week, focus_lane=focus_lane)

    details = delivery_details(result)

    # Export analysis tables
    outputs = {
        "lane_priorities": result["lanes"],
        "lane_monthly": result["lane_monthly"],
        "states": result["states"],
        "monthly": result["monthly"],
        "alerts": alerts
    }

    if weekly is not None:
        outputs["week_lane_deliveries"] = weekly["by_lane"]
        outputs["week_lane_trend"] = weekly["trend"]

    for name in ["carrier_handoff", "review_scores_by_delay"]:
        if name in details:
            outputs[name] = details[name].round(2)

    for name, data in outputs.items():
        data.to_csv(tables / f"{name}.csv", index=False)

    # Export historical KPIs
    (tables / "metrics.json").write_text(
        json.dumps(result["kpis"], indent=2),
        encoding="utf-8"
    )

    # Export weekly KPIs
    if weekly is not None:
        weekly_metrics = {
            key: value
            for key, value in weekly.items()
            if key not in ["by_lane", "trend"]
        }

        (tables / "weekly_metrics.json").write_text(
            json.dumps(weekly_metrics, indent=2),
            encoding="utf-8"
        )

    # Generate reports
    save_charts(result, directory / "figures", weekly=weekly)

    write_excel(
        result, directory / "operations_workbook.xlsx", weekly=weekly
    )

    write_memo(result, directory / "01_insight_memo.pdf", details=details)

    build_html(
        result, directory / "weekly_brief.html", week, alerts, weekly
    )

    return result, alerts
