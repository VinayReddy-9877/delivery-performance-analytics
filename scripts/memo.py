"""Write a one-page delivery performance memo."""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle

def write_memo(result, file):

    kpis = result["kpis"]
    lane = result["priority"]
    episode = result["episode"]
    distance = result["distance"]

    name = lane["lane"].replace(" → ", " to ")

    # Report formatting
    body = ParagraphStyle(
        "Body", fontSize=10, leading=13, spaceAfter=6
    )

    title = ParagraphStyle(
        "Title", parent=body,
        fontSize=17, leading=21, spaceAfter=12
    )

    heading = ParagraphStyle(
        "Heading", parent=body,
        fontName="Helvetica-Bold", spaceBefore=9
    )

    content = [
        Paragraph("Delivery Performance | Operations Brief", title),
        Paragraph(
            f"<b>Priority:</b> Investigate sustained delivery delays on {name}.",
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
                "Late-order merchandise value",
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
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7)
    ]))

    content.append(table)

    # Explain changes in delivery performance
    if episode:

        content.extend([
            Paragraph("What changed", heading),

            Paragraph(
                f"Average delivery time increased from "
                f"{outside['actual_days']:.1f} to "
                f"{during['actual_days']:.1f} days during the delay period. "
                f"Promised time changed from {outside['promise_days']:.1f} "
                f"to {during['promise_days']:.1f} days. "
                f"The five sellers with the most late orders accounted for "
                f"{episode['top5_late']:,} of "
                f"{lane['late_orders']:,.0f} late orders on the lane. "
                "Check carrier handoff dates to separate handling "
                "from transit time.",
                body
            )
        ])

    # Business recommendations
    content.extend([
        Paragraph("Recommended action", heading),

        Paragraph(
            "<b>Logistics operations:</b> Escalate on the second "
            "consecutive qualifying week for a cross-state lane "
            "with at least 50 deliveries, 15 late orders and twice "
            "the earlier same-state late rate. "
            "Check handoff and carrier records. "
            "Track the weekly late rate against the threshold.",
            body
        ),

        Paragraph(
            "<b>Customer operations:</b> Review satisfaction scores "
            "and cancelled or undelivered orders using the "
            "original source tables.",
            body
        ),

        Paragraph("Scope and limitations", heading),

        Paragraph(
            f"Historical delivered-status orders with item records; "
            f"{kpis['unassessed_in_extract']:,} orders have no assessable "
            "outcome. Lane comparisons use single-seller orders. "
            "Distance is estimated from ZIP coordinates. "
            "Benchmark excess is a scenario, not proven savings. "
            "Handoff, review and cancellation results are not included here.",
            body
        )
    ])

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


    