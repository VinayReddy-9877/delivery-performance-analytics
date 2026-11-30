"""Generate the delivery performance report."""

from html import escape


def make_table(headers, rows):

    table = "<table><tr>"

    for header in headers:
        table += f"<th>{escape(str(header))}</th>"

    table += "</tr>"

    for row in rows:
        table += "<tr>"

        for value in row:
            table += f"<td>{escape(str(value))}</td>"

        table += "</tr>"

    return table + "</table>"


def build_html(result, output, week, alerts, weekly=None):

    k = result["kpis"]
    focus = result["priority"]
    episode = result["episode"]
    distance = result["distance"]
    baseline = result["baseline"]

    lane = escape(focus["lane"])
    cross_rate = result["comparison_rates"]["other_cross_state_excluding_priority"]
    cross_excess = focus["late_orders"] - focus["orders"] * cross_rate

    doc = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Olist Delivery Performance</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 1000px;
                margin: 30px auto;
                padding: 20px;
                line-height: 1.6;
                color: #263746;
            }
            h1, h2 { color: #193B53; }
            table { width: 100%; border-collapse: collapse; }
            th, td { padding: 10px; border: 1px solid #ddd; text-align: left; }
            th { background: #193B53; color: white; }
            img { max-width: 100%; height: auto; }
        </style>
    </head>
    <body>
        <h1>Delivery Performance Report</h1>
        <p>Identify shipping lanes with the most excess late orders.</p>
    """

    if week:
        doc += f"<p>Historical week of {escape(str(week))}</p>"

    # Weekly performance
    if weekly is not None:

        rate = weekly["late_rate"]
        prior = weekly["baseline"]

        rows = [
            ["Week beginning", weekly["week_start"]],
            ["Completed deliveries", f"{weekly['orders']:,}"],
            ["Late deliveries", f"{weekly['late_orders']:,}"],
            ["Late rate", f"{rate:.1%}" if rate is not None else "Unavailable"],
            ["Earlier same-state rate", f"{prior:.1%}" if prior is not None else "Insufficient history"],
            ["Flagged lanes", len(alerts)]
        ]

        doc += "<h2>Weekly Delivery Performance</h2>"
        doc += make_table(["Metric", "Value"], rows)

        flagged = ", ".join(alerts["lane"].astype(str)) if len(alerts) else "None"

        doc += f"""
        <p>Flagged lanes: {escape(flagged)}</p>
        <p>Weekly metrics use completed single-seller deliveries.
        Alerts detect delays after delivery, not at purchase time.</p>
        <img src="figures/weekly_lane_trend.png" alt="Weekly late rate">
        """

        rows = [
            [r.lane, f"{r.orders:,}", f"{r.late_orders:,}", f"{r.late_rate:.1%}"]
            for r in weekly["by_lane"].head(8).itertuples(index=False)
        ]

        doc += make_table(["Lane", "Completed", "Late", "Late rate"], rows)

        doc += """
        <p>The historical analysis below uses the full dataset,
        including records after the selected week.</p>
        """

    # Historical KPIs
    rows = [
        ["Total orders", f"{k['total_orders']:,}"],
        ["Assessed deliveries", f"{k['assessed_orders']:,}"],
        ["Late orders", f"{k['late_orders']:,}"],
        ["Late-delivery rate", f"{k['late_rate']:.1%}"],
        ["Total GMV", f"BRL {k['gmv_brl']:,.2f}"],
        ["Late-order GMV", f"BRL {k['late_gmv_brl']:,.2f}"]
    ]

    doc += "<h2>Historical Delivery Performance</h2>"
    doc += make_table(["Metric", "Value"], rows)

    # Priority shipping lane
    doc += f"""
    <h2>Priority Lane: {lane}</h2>

    <p>{focus['late_orders']:,} of {focus['orders']:,} assessed orders
    were late ({focus['late_rate']:.1%}).</p>

    <p>Same-state benchmark: {baseline:.1%}.
    Excess late orders: {focus['excess_late']:,.0f}.</p>

    <p>Other cross-state lanes: {cross_rate:.1%}.
    Excess against this benchmark: {cross_excess:,.0f}.</p>
    """

    # Delay period comparison
    if episode:

        during = episode["during"]
        outside = episode["outside"]

        rows = [
            ["Late rate", f"{during['rate']:.1%}", f"{outside['rate']:.1%}"],
            ["Actual delivery time", f"{during['actual_days']:.1f} days",
             f"{outside['actual_days']:.1f} days"],
            ["Promised delivery time", f"{during['promise_days']:.1f} days",
             f"{outside['promise_days']:.1f} days"]
        ]

        doc += f"<h2>Delay Period: {episode['start']} to {episode['end']}</h2>"
        doc += make_table(["Metric", "During", "Outside"], rows)

        doc += f"""
        <p>Estimated excess at the outside-period late rate:
        {episode['scenario_excess']:,.0f} orders.</p>

        <p>Late-order merchandise value: BRL {during['late_gmv']:,.0f}.</p>

        <p>Check carrier handoff dates to separate handling and transit time.</p>
        """

    # Distance comparison
    if distance:

        doc += f"""
        <h2>Distance Comparison</h2>
        <p>Excess late orders: {distance['excess']:,.0f},
        based on {distance['orders']:,} matched orders.
        Orders excluded: {distance['excluded']:,}.</p>
        """

    doc += """
    <img src="figures/priority_lane_by_month.png" alt="Priority lane trend">

    <h2>Shipping Lane Ranking</h2>
    <img src="figures/lane_excess.png" alt="Excess late orders by lane">
    """

    rows = [
        [
            r.lane,
            f"{r.orders:,}",
            f"{r.late_orders:,}",
            f"{r.late_rate:.1%}",
            f"{r.excess_late:,.0f}"
        ]
        for r in result["lanes"].head(8).itertuples(index=False)
    ]

    doc += make_table(
        ["Lane", "Assessed", "Late", "Late rate", "Excess late"], rows
    )

    # Recommended actions
    rows = [
        [
            "Logistics operations",
            "Two consecutive cross-state delivery weeks with 50+ deliveries, "
            "15+ late orders and at least twice the earlier same-state rate.",
            "Check handoff and carrier records. Escalate once per streak.",
            "Weekly late rate and count"
        ],
        [
            "Customer operations",
            "Original reviews and order statuses available",
            "Compare review scores by delay and investigate undelivered orders.",
            "Review score, cancellation rate and non-delivery rate"
        ]
    ]

    doc += "<h2>Recommended Actions</h2>"
    doc += make_table(["Owner", "Trigger", "Action", "KPI"], rows)

    # Data limitations
    doc += f"""
    <h2>Data and Limitations</h2>

    <p>Source: Olist e-commerce dataset (2016–2018).</p>

    <p>The prepared dataset contains delivered-status orders with item records.
    {k['unassessed_in_extract']:,} orders could not be assessed for lateness.
    Multi-seller orders are excluded from lane analysis.</p>

    <p>Excess late orders are a benchmark comparison, not a causal estimate
    or guaranteed savings. Late-order GMV is not confirmed revenue loss.</p>

    <p>Weekly reports use historical data, not a live delivery feed.</p>

    </body>
    </html>
    """

    output.write_text(doc, encoding="utf-8")

    