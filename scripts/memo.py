"""Write a one-page delivery performance memo."""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle

def write_memo(result, file, details=None):
    details = details or {}

    kpis = result["kpis"]
    lane = result["priority"]
    episode = result["episode"]
    distance = result["distance"]

    name = lane["lane"].replace(" \u2192 ", " to ")

    # Report formatting
    body = ParagraphStyle(
        "Body", fontSize=10, leading=12, spaceAfter=5
    )

    title = ParagraphStyle(
        "Title", parent=body,
        fontSize=17, leading=21, spaceAfter=12
    )

    heading = ParagraphStyle(
        "Heading", parent=body,
        fontName="Helvetica-Bold", spaceBefore=6
    )

    content = [
        Paragraph("Delivery Performance | Operations Brief", title),
        Paragraph(
            f"<b>Priority:</b> Review the historical delay period on {name}.",
            body
        )
    ]

    # Delivery performance metrics
    rows = [
        ["Metric", "Result"],

        [
            "Overall late deliveries",
            f"{kpis['late_orders']:,} of "
            f"{kpis['assessed_orders']:,} ({kpis['late_rate']:.1%})"
        ],

        [
            name,
            f"{lane['late_orders']:,.0f} of "
            f"{lane['orders']:,.0f} ({lane['late_rate']:.1%})"
        ],

        ["Same-state benchmark", f"{result['baseline']:.1%}"],

        [
            "Excess late orders",
            f"{lane['excess_late']:,.0f} above benchmark"
        ]
    ]

    # Delay period findings
    if episode:

        during = episode["during"]
        outside = episode["outside"]

        rows.extend([
            [
                "Delay period",
                f"{episode['start']} to {episode['end']}"
            ],
            [
                "Late rate during / outside",
                f"{during['rate']:.1%} / {outside['rate']:.1%}"
            ],
            [
                "Excess at outside-period rate",
                f"{episode['scenario_excess']:,.0f} orders"
            ],
            [
                "Delay-period late merchandise value",
                f"BRL {during['late_gmv']:,.0f} (not revenue loss)"
            ]
        ])

    if distance:
        rows.append([
            "Distance-adjusted excess",
            f"{distance['excess']:,.0f} on "
            f"{distance['orders']:,} comparable orders"
        ])

    # Format the results table
    table = Table(rows, colWidths=[205, 275], hAlign="LEFT")

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B56")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.whitesmoke]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5)
    ]))

    content.append(table)

    content.append(Paragraph("What changed", heading))
    if episode:
        content.append(Paragraph(
            f"Average delivery time rose from {outside['actual_days']:.1f} to "
            f"{during['actual_days']:.1f} days; promised time moved from "
            f"{outside['promise_days']:.1f} to {during['promise_days']:.1f} days.", body
        ))

    sellers = details.get("sellers")
    if sellers and lane["orders"] and lane["late_orders"]:
        order_share = sellers["top5_orders"] / lane["orders"]
        late_share = sellers["top5_late"] / lane["late_orders"]
        top_n = min(5, sellers["seller_count"])
        content.append(Paragraph(
            f"Among {sellers['seller_count']:,} sellers, the top {top_n} by late "
            f"orders accounted for {order_share:.1%} of orders and {late_share:.1%} "
            "of late orders on the route.", body
        ))

    handoff = details.get("carrier_handoff")
    handoff_available = (
        handoff is not None and handoff["valid_timeline_orders"].gt(0).all()
    )
    if handoff_available:
        periods = handoff.set_index("period")
        before = periods.loc["Outside"]
        after = periods.loc["During"]
        transit_change = (after["avg_carrier_to_customer_days"]
                          - before["avg_carrier_to_customer_days"])
        actual_change = after["avg_actual_days"] - before["avg_actual_days"]
        share = transit_change / actual_change if actual_change > 0 else None
        contribution = (
            f"Transit accounted for {share:.0%} of the increase. "
            if share is not None and 0 <= share <= 1 else ""
        )
        content.append(Paragraph(
            f"Carrier-to-customer time changed from {before['avg_carrier_to_customer_days']:.1f} "
            f"to {after['avg_carrier_to_customer_days']:.1f} days; purchase-to-handoff "
            f"time changed from {before['avg_purchase_to_handoff_days']:.1f} to "
            f"{after['avg_purchase_to_handoff_days']:.1f} days "
            f"({int(handoff['valid_timeline_orders'].sum()):,} valid timelines). "
            + contribution + "This identifies where time changed, not its cause.", body
        ))

    reviews = details.get("review_scores_by_delay")
    review_available = False
    if reviews is not None:
        scores = reviews.set_index("delay_group")
        ontime = scores.loc["On time or early"]
        late = scores.loc["All late"]
        review_available = ontime["reviewed_orders"] > 0 and late["reviewed_orders"] > 0
        if review_available:
            content.append(Paragraph(
                f"Across assessed orders with reviews, late orders averaged "
                f"{late['avg_review_score']:.2f}/5 versus {ontime['avg_review_score']:.2f}/5 "
                "for on-time orders. This is an association, not a causal estimate.", body
            ))

    content.extend([
        Paragraph("Recommended action", heading),
        Paragraph(
            "Review carrier and shipment records for the affected period. "
            "Escalate on the second consecutive qualifying week for cross-state routes "
            "with at least 50 deliveries, 15 late orders and twice the earlier "
            "same-state late rate. Prioritise communication with delayed customers.", body
        ),
        Paragraph("Scope and limitations", heading),
        Paragraph(
            f"Historical delivered-status orders with items; "
            f"{kpis['unassessed_in_extract']:,} unassessed. Route comparisons use "
            "single-seller orders and approximate ZIP-based distances. "
            "Excess late orders are a benchmark comparison, not proven savings. "
            "Cancelled and undelivered orders are outside this memo's scope.", body
        )
    ])

    if not handoff_available or not review_available:
        missing = []
        if not handoff_available:
            missing.append("carrier handoff")
        if not review_available:
            missing.append("customer reviews")
        content.append(Paragraph(
            "Not included: " + " and ".join(missing)
            + ". Original source data and suitable records are required.", body
        ))

    # Save the PDF
    pdf = SimpleDocTemplate(
        str(file),
        pagesize=A4,
        leftMargin=48,
        rightMargin=48,
        topMargin=42,
        bottomMargin=42
    )

    pdf.build(content)
