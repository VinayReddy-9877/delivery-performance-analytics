"""Save delivery analysis results and reports."""

import json

from .analysis import calculate, lane_alerts, weekly_deliveries
from .charts import save_charts
from .excel import write_excel
from .memo import write_memo
from .report_html import build_html


def write_reports(orders, items, directory, week=None):
    directory.mkdir(parents=True, exist_ok=False)

    tables = directory / "tables"
    tables.mkdir()

    result = calculate(orders)
    alerts = lane_alerts(result, week)

    # Show the alerted route with the most late orders.
    focus_lane = alerts.iloc[0]["lane"] if not alerts.empty else None

    weekly = weekly_deliveries(result, week, focus_lane=focus_lane)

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

    write_memo(result, directory / "01_insight_memo.pdf")

    build_html(
        result, directory / "weekly_brief.html", week, alerts, weekly
    )

    return result, alerts


