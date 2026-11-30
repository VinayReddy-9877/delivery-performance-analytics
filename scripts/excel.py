"""Create the Excel delivery performance workbook."""

import xlsxwriter


def write_excel(result, path, weekly=None):

    kpis = result["kpis"]
    baseline = result["baseline"]

    source = result["lane_monthly"].sort_values(["month", "lane"])
    lanes = result["lanes"].head(20)
    states = result["states"]
    monthly = result["monthly"]

    with xlsxwriter.Workbook(str(path)) as workbook:

        # Workbook formats
        header = workbook.add_format({
            "bold": True,
            "bg_color": "#193B53",
            "font_color": "#FFFFFF"
        })

        title = workbook.add_format({
            "bold": True,
            "font_size": 16,
            "font_color": "#193B53"
        })

        money = workbook.add_format({"num_format": '"R$ "#,##0.00'})
        integer = workbook.add_format({"num_format": "#,##0"})
        percent = workbook.add_format({"num_format": "0.0%"})
        decimal = workbook.add_format({"num_format": "#,##0.0"})

        editable = workbook.add_format({
            "bg_color": "#E8F4F2",
            "num_format": "0.0"
        })

        note = workbook.add_format({
            "italic": True,
            "font_color": "#666666",
            "text_wrap": True
        })

        source_end = len(source) + 1

        def raw_range(column):
            return f"'Lane data'!${column}$2:${column}${source_end}"


        # 1. Delivery KPI overview

        overview = workbook.add_worksheet("Overview")

        overview.hide_gridlines(2)
        overview.set_column("A:A", 43)
        overview.set_column("B:B", 24)

        overview.write("A1", "Delivery Performance", title)
        overview.merge_range(
            "A2:D2", "Historical Olist delivery data", note
        )

        overview.write_row("A4", ["KPI", "Value"], header)

        metrics = [
            ("Total orders", kpis["total_orders"], integer),
            ("Assessed deliveries", kpis["assessed_orders"], integer),
            ("Late orders", kpis["late_orders"], integer),
            ("Late-delivery rate", kpis["late_rate"], percent),
            ("Total merchandise value", kpis["gmv_brl"], money),
            ("Merchandise value of late orders", kpis["late_gmv_brl"], money),
            ("Unassessed orders", kpis["unassessed_in_extract"], integer)
        ]

        for row, (label, value, cell_format) in enumerate(metrics, 4):

            overview.write(row, 0, label)
            overview.write_number(row, 1, value, cell_format)

        overview.write_formula(
            "B8", "=IFERROR(B7/B6,0)", percent, kpis["late_rate"]
        )

        overview.merge_range(
            "A14:D14",
            "An order is late when its delivery date exceeds the promised date.",
            note
        )

        overview.merge_range(
            "A15:D15",
            "Merchandise value on late orders is not confirmed revenue loss.",
            note
        )


        # 2. Monthly shipping lane data

        raw = workbook.add_worksheet("Lane data")

        raw.freeze_panes(1, 0)
        raw.set_column("A:B", 18)
        raw.set_column("C:D", 16, integer)
        raw.set_column("E:E", 22, money)

        columns = ["Month", "Lane", "Assessed", "Late", "Late GMV (BRL)"]

        raw.write_row(0, 0, columns, header)

        for row, record in enumerate(source.itertuples(index=False), 1):

            raw.write_row(row, 0, [
                record.month,
                record.lane,
                int(record.orders),
                int(record.late_orders),
                float(record.late_gmv_brl)
            ])

        if not source.empty:
            raw.add_table(0, 0, len(source), 4, {
                "name": "LaneMonthData",
                "style": "Table Style Medium 2",
                "columns": [{"header": name} for name in columns]
            })


        # 3. Shipping lane scorecard

        score = workbook.add_worksheet("Lane scorecard")

        score.hide_gridlines(2)
        score.freeze_panes(7, 1)
        score.set_column("A:A", 46)
        score.set_column("B:H", 20)

        score.write("A1", "Shipping Lane Scorecard", title)

        score.write("A2", "Review threshold (multiplier)")
        score.write_number("B2", 2.0, editable)

        score.write("A3", "Same-state benchmark")
        score.write_number("B3", baseline, percent)

        score.merge_range(
            "A4:H4",
            "Review lanes with at least 50 orders and a late rate above "
            "or equal to the benchmark multiplied by the review threshold. "
            "Weekly alerts use a separate rule.",
            note
        )

        score.set_row(3, 32)

        score.write_row("A7", [
            "Lane", "Assessed", "Late", "Late GMV",
            "Late rate", "Expected late", "Excess late", "Flag"
        ], header)

        for row, record in enumerate(lanes.itertuples(index=False), 8):

            score.write(f"A{row}", record.lane)

            # Calculate lane totals from the source worksheet.
            for column, source_column, value, cell_format in [
                ("B", "C", int(record.orders), integer),
                ("C", "D", int(record.late_orders), integer),
                ("D", "E", float(record.late_gmv_brl), money)
            ]:
                formula = (
                    f'=SUMIFS({raw_range(source_column)},'
                    f'{raw_range("B")},A{row})'
                )

                score.write_formula(
                    f"{column}{row}", formula, cell_format, value
                )

            score.write_formula(
                f"E{row}", f"=IFERROR(C{row}/B{row},0)",
                percent, record.late_rate
            )

            score.write_formula(
                f"F{row}", f"=B{row}*$B$3",
                decimal, record.benchmark_late
            )

            score.write_formula(
                f"G{row}", f"=C{row}-F{row}",
                decimal, record.excess_late
            )

            flag = (
                "REVIEW"
                if record.orders >= 50 and record.late_rate >= 2 * baseline
                else "Monitor"
            )

            score.write_formula(
                f"H{row}",
                f'=IF(AND(B{row}>=50,E{row}>=$B$2*$B$3),"REVIEW","Monitor")',
                None, flag
            )

        score.autofilter(6, 0, 6 + len(lanes), 7)

        review_format = workbook.add_format({
            "bg_color": "#FDE9DB",
            "font_color": "#A32B19",
            "bold": True
        })

        if not lanes.empty:
            score.conditional_format(7, 7, 6 + len(lanes), 7, {
                "type": "text",
                "criteria": "containing",
                "value": "REVIEW",
                "format": review_format
            })


        # 4. Monthly late rates for the top five lanes

        matrix = workbook.add_worksheet("Month x lane")

        matrix.freeze_panes(1, 1)
        matrix.set_column("A:A", 16)
        matrix.set_column("B:F", 18)

        top_lanes = lanes.head(5)["lane"].tolist()
        months = sorted(source["month"].unique())

        matrix.write_row(0, 0, ["Month"] + top_lanes, header)

        for row, month in enumerate(months, 2):

            matrix.write(f"A{row}", month)

            for column, lane in enumerate(top_lanes, 1):

                letter = xlsxwriter.utility.xl_col_to_name(column)

                late = (
                    f'SUMIFS({raw_range("D")},'
                    f'{raw_range("A")},$A{row},'
                    f'{raw_range("B")},{letter}$1)'
                )

                total = (
                    f'SUMIFS({raw_range("C")},'
                    f'{raw_range("A")},$A{row},'
                    f'{raw_range("B")},{letter}$1)'
                )

                records = source.loc[
                    (source["month"] == month)
                    & (source["lane"] == lane)
                ]

                order_count = records["orders"].sum()

                rate = (
                    records["late_orders"].sum() / order_count
                    if order_count else ""
                )

                matrix.write_formula(
                    row - 1, column,
                    f'=IF({total}=0,"",{late}/{total})',
                    percent, rate
                )

        if months and top_lanes:
            matrix.conditional_format(
                1, 1, len(months), len(top_lanes),
                {
                    "type": "3_color_scale",
                    "min_color": "#E6F5F1",
                    "mid_color": "#F8EBC2",
                    "max_color": "#F2C2BC"
                }
            )


        # 5. Delivery performance by customer state

        state = workbook.add_worksheet("States")

        state.freeze_panes(1, 0)
        state.set_column("A:A", 15)
        state.set_column("B:C", 18, integer)
        state.set_column("D:E", 22, percent)

        state.write_row(0, 0, [
            "State", "Assessed", "Late",
            "Late rate", "Share of all late"
        ], header)

        for row, record in enumerate(states.itertuples(index=False), 2):

            state.write_row(f"A{row}", [
                record.customer_state,
                int(record.orders),
                int(record.late_orders)
            ])

            state.write_formula(
                f"D{row}", f"=IFERROR(C{row}/B{row},0)",
                percent, record.late_rate
            )

            state.write_formula(
                f"E{row}", f"=IFERROR(C{row}/Overview!$B$7,0)",
                percent, record.share_of_all_late
            )


        # 6. Overall monthly delivery trend

        trend = workbook.add_worksheet("Monthly trend")

        trend.set_column("A:A", 16)
        trend.set_column("B:C", 18, integer)
        trend.set_column("D:D", 18, percent)

        trend.write_row(0, 0, [
            "Month", "Assessed", "Late", "Late rate"
        ], header)

        for row, record in enumerate(monthly.itertuples(index=False), 2):

            trend.write_row(f"A{row}", [
                record.month,
                int(record.orders),
                int(record.late_orders)
            ])

            trend.write_formula(
                f"D{row}", f"=IFERROR(C{row}/B{row},0)",
                percent, record.late_rate
            )

        chart = workbook.add_chart({"type": "line"})

        chart.add_series({
            "name": "Late-delivery rate",
            "categories": ["Monthly trend", 1, 0, len(monthly), 0],
            "values": ["Monthly trend", 1, 3, len(monthly), 3]
        })

        chart.set_title({"name": "Late Rate by Purchase Month"})
        chart.set_y_axis({"num_format": "0%"})
        chart.set_legend({"none": True})

        trend.insert_chart("F2", chart)


        # 7. Weekly completed delivery performance

        if weekly is not None:

            week = workbook.add_worksheet("This week")

            week.hide_gridlines(2)
            week.set_column("A:A", 45)
            week.set_column("B:E", 23)

            week.write("A1", "Weekly Delivery Performance", title)
            week.merge_range(
                "A2:E2",
                "Orders grouped by completed delivery date.",
                note
            )

            week.write("A4", "Week beginning")
            week.write("B4", weekly["week_start"])

            week.write("A5", "Completed deliveries (single seller)")
            week.write_number("B5", weekly["orders"], integer)

            week.write("A6", "Late deliveries")
            week.write_number("B6", weekly["late_orders"], integer)

            week.write("A7", "Late rate")

            weekly_rate = weekly["late_rate"]

            week.write_formula(
                "B7", '=IFERROR(B6/B5,"")',
                percent, weekly_rate if weekly_rate is not None else ""
            )

            week.write("A8", "Historical same-state benchmark")

            if weekly["baseline"] is not None:
                week.write_number("B8", weekly["baseline"], percent)

            week.write_row("A10", [
                "Lane", "Completed", "Late",
                "Late rate", "Benchmark multiple"
            ], header)

            weekly_lanes = weekly["by_lane"].head(20)

            for row, record in enumerate(weekly_lanes.itertuples(index=False), 11):

                week.write(f"A{row}", record.lane)
                week.write_number(f"B{row}", int(record.orders), integer)
                week.write_number(f"C{row}", int(record.late_orders), integer)

                week.write_formula(
                    f"D{row}", f"=IFERROR(C{row}/B{row},0)",
                    percent, record.late_rate
                )

                if weekly["baseline"]:
                    week.write_number(f"E{row}", record.multiple, decimal)

            week.autofilter(9, 0, 9 + len(weekly_lanes), 4)


            