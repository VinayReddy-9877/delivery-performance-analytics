# Delivery Performance Analytics & Reporting Automation

An independent data analytics project using Python, PostgreSQL and Excel to investigate delivery delays, compare shipping routes, analyse customer reviews and generate weekly operational reports.

The project uses historical order data from Olist, a Brazilian e-commerce marketplace, covering 2016–2018.

## Business Problem

Late deliveries affect customer satisfaction and expose merchandise value to operational risk. However, an overall late-delivery rate does not explain which shipping routes require attention, when performance deteriorated or where delays occurred.

This project addresses five business questions:

- Which states and shipping routes contribute the most to late deliveries?
- Are delivery delays concentrated within specific periods or sellers?
- Does shipping distance explain poor delivery performance?
- At which stage of the delivery process did delays increase?
- How can an operations team monitor recurring delivery problems through weekly reports?

## Summary of Findings

- Analysed 96,478 orders: 6,534 deliveries were late (6.77%), associated with BRL 985,924.34 in merchandise value.
- São Paulo to Rio de Janeiro (SP → RJ) recorded a 31.50% late-delivery rate during November 2017–March 2018, compared with 4.56% outside that period. Approximately 94% of the increase in delivery time among orders with valid timestamps occurred after carrier handoff.
- Late orders averaged 2.27/5 in customer reviews versus 4.29/5 for on-time orders. Revised escalation rules reduced flagged weeks from 34 to 5 across 42 historical weeks.

## Key Performance Indicators

### Metric Definitions

- **Late delivery:** The actual delivery calendar date is after the promised delivery calendar date. Delivery on the promised date is on time. Orders without assessable delivery dates are excluded from the rate denominator.
- **Benchmark:** The late-delivery rate of assessed same-state, single-seller orders (4.56% across the historical dataset).
- **Excess late deliveries:** Observed late orders minus (assessed route orders × benchmark rate). This is a ranking aid, not a savings estimate.
- **Merchandise value:** Sum of item prices, excluding freight charges.

| Metric | Result |
|---|---:|
| Orders analysed | 96,478 |
| Order-item records | 110,197 |
| Assessed deliveries | 96,470 |
| Late deliveries | 6,534 |
| Late-delivery rate | 6.77% |
| On-time delivery rate | 93.23% |
| Total merchandise value | BRL 13,221,498.11 |
| Merchandise value of late orders | BRL 985,924.34 |
| Orders without assessable delivery dates | 8 |
| Same-state late-delivery benchmark | 4.56% |

## Delivery Performance Charts

![Monthly delivery performance](report/figures/all_months.png)

![Shipping route prioritisation](report/figures/lane_excess.png)

![Priority route monthly performance](report/figures/priority_lane_by_month.png)

![Weekly shipping route performance](report/figures/weekly_lane_trend.png)

## Key Findings

### 1. São Paulo to Rio de Janeiro was the highest-priority shipping route

The SP → RJ route recorded:

| Metric | Result |
|---|---:|
| Assessed deliveries | 8,048 |
| Late deliveries | 1,147 |
| Late-delivery rate | 14.25% |
| Contribution to all late deliveries | 17.55% |
| Total merchandise value | BRL 1,043,423.01 |
| Merchandise value of late orders | BRL 152,857.51 |
| Excess late deliveries against same-state benchmark | 780 |
| Excess late deliveries against distance-adjusted benchmark | 720 |

The route remained a priority after accounting for approximate shipping distance. The distance-adjusted comparison covered 8,021 deliveries with available distance measurements.

### 2. Delivery performance deteriorated between November 2017 and March 2018

The analysis identified a five-month period of poor delivery performance on the SP → RJ route, based on order purchase month.

| Metric | Delay period | Outside delay period |
|---|---:|---:|
| Assessed deliveries | 2,895 | 5,153 |
| Late deliveries | 912 | 235 |
| Late-delivery rate | 31.50% | 4.56% |
| Average actual delivery time | 23.21 days | 12.49 days |
| Average promised delivery time | 26.02 days | 26.59 days |

During this period, actual delivery time increased by approximately 10.72 days, while promised delivery time changed by less than one day. The period accounted for essentially all 780 excess late deliveries on the route against the historical same-state benchmark. Outside the period, the route matched that benchmark when rounded to two decimal places (4.56%).

### 3. Most of the additional delivery time occurred after carrier handoff

Delivery timestamps were used to separate purchase-to-carrier time from carrier-to-customer time.

| Delivery stage | Delay period | Outside delay period |
|---|---:|---:|
| Purchase to carrier handoff | 3.84 days | 3.18 days |
| Carrier handoff to customer | 19.36 days | 9.33 days |

Carrier-to-customer time increased by approximately 10.04 days, accounting for around 94% of the increase in average delivery time among orders with valid timestamps.

Across the full history of the SP → RJ route, the five sellers with the most late deliveries, among 1,002 sellers, accounted for 11.95% of assessed orders (962 of 8,048) and 16.39% of late orders (188 of 1,147). Most late deliveries occurred across the remaining sellers.

These findings suggest that the post-handoff delivery process requires further investigation. The available data does not establish which carrier, seller or operational issue caused the delays.

[Carrier handoff summary (CSV)](report/tables/carrier_handoff.csv)

### 4. Longer delivery delays were associated with lower customer review scores

| Delivery performance | Average review score |
|---|---:|
| On time | 4.29 / 5 |
| Late by 1–3 days | 3.29 / 5 |
| Late by 4–9 days | 2.01 / 5 |
| Late by 10 or more days | 1.70 / 5 |
| All late deliveries | 2.27 / 5 |

Late deliveries received an average review score 2.02 points lower than on-time deliveries.

This is an observed association. Other factors, including product quality and customer service, may also influence review scores.

[Review scores by delay (CSV)](report/tables/review_scores_by_delay.csv)

## Business Recommendations

| Finding | Recommended action |
|---|---|
| Almost all of the SP → RJ excess late deliveries occurred during November 2017–March 2018 | Review shipment and carrier records for the affected period; use two-week escalation alerts to monitor recurring issues rather than treating the route as permanently underperforming |
| Carrier-to-customer time increased by 10.04 days, accounting for approximately 94% of the increase in delivery duration among orders with valid timestamps | Investigate transit operations, shipment tracking and carrier capacity |
| Delays were distributed across multiple sellers | Review route-level operations alongside individual seller performance |
| Review scores declined as delays increased | Prioritise communication and customer support for delayed orders |
| Weekly flags occurred frequently under the original rule | Apply volume thresholds and recurring-delay conditions before escalation |

## Dataset

**Source:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

**Period:** 2016–2018

**Licence:** [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

The dataset contains anonymised commercial records from multiple Brazilian marketplaces.

| Raw dataset | Records |
|---|---:|
| Orders | 99,441 |
| Order items | 112,650 |
| Customers | 99,441 |
| Sellers | 3,095 |
| Products | 32,951 |
| Payments | 103,886 |
| Reviews | 99,224 |
| Geolocation | 1,000,163 |
| Product category translations | 71 |

The raw dataset is excluded from version control. Prepared datasets contain cleaned and transformed records derived from the original Olist data. The bundled prepared files support delivery KPIs, route analysis and weekly alerts. Carrier handoff, review-score and order-status analyses (notebooks 03–04 and SQL queries 14–16) also require original Olist files in `data/raw/`.

## Data Cleaning and Preparation

Python, Pandas and NumPy were used to prepare the analytical datasets.

- Checked missing values, duplicate records, primary keys and foreign-key relationships.
- Converted order timestamps and calculated actual and promised delivery durations.
- Selected orders marked as delivered with corresponding item records.
- Aggregated order-item records before joining them to the order-level dataset to prevent double counting.
- Standardised customer locations, seller locations and product categories.
- Excluded ambiguous seller routes for multi-seller orders from single-seller route comparisons.
- Filtered geolocation records using approximate Brazilian geographical bounds and calculated representative ZIP-code coordinates.
- Estimated straight-line shipping distance using the Haversine formula.
- Reconciled order-level and item-level merchandise values.
- Retained missing delivery measurements instead of incorrectly classifying them as on-time deliveries.

### Prepared datasets

| File | Grain | Records |
|---|---|---:|
| `orders_history.csv` | One row per order | 96,478 |
| `order_items.csv` | One row per order item | 110,197 |

The order-level and item-level merchandise values reconcile with no discrepancy to the nearest cent.

## SQL Analysis

PostgreSQL was used for staging, cleaning, analytical tables, business queries and data reconciliation.

The project contains 16 business analysis queries.

| No. | Analysis |
|---:|---|
| 1 | Monthly order growth |
| 2 | Late-order merchandise value by state |
| 3 | Same-state and cross-state delivery performance |
| 4 | Monthly seller ranking |
| 5 | Rolling 30-day seller performance |
| 6 | Three consecutive weeks of poor seller performance |
| 7 | Delivery-time percentiles |
| 8 | Late-delivery severity |
| 9 | Monthly excess late deliveries by route |
| 10 | Delivery performance KPIs |
| 11 | Priority route delay-period analysis |
| 12 | Distance-adjusted delivery benchmark |
| 13 | Seller concentration analysis |
| 14 | Carrier handoff and transit-time analysis |
| 15 | Customer review scores by delivery delay |
| 16 | Order status distribution |

SQL techniques used include joins, common table expressions, conditional aggregation, window functions, ranking, rolling calculations, date functions and percentile calculations.

All 16 queries were executed successfully against a local PostgreSQL database.

See [SQL analysis](sql/04_analysis/).

## Python and Statistical Analysis

Four Jupyter notebooks cover exploratory data analysis, statistical comparisons and business interpretation.

| Notebook | Analysis |
|---|---|
| [01 – Late delivery overview](analysis/01_late_delivery_overview.ipynb) | Data profiling, missing values, delivery KPIs and state-level performance |
| [02 – Lane prioritisation](analysis/02_lane_prioritization.ipynb) | Shipping route comparisons, excess late deliveries and delay-period analysis |
| [03 – Delivery time and sellers](analysis/03_delivery_time_and_sellers.ipynb) | Distance adjustment, delivery duration, seller concentration and carrier handoff |
| [04 – Reviews and order status](analysis/04_reviews_and_order_status.ipynb) | Customer satisfaction, delay severity and order status distribution |

Statistical and analytical methods include:

- Descriptive statistics and percentile analysis
- Wilson confidence intervals for delivery rates
- Historical benchmark comparisons
- Distance-adjusted benchmarking
- Time-series and delivery-duration comparisons
- Seller concentration analysis

All four notebooks were executed successfully.

## Excel Operations Workbook

The [Excel operations workbook](report/operations_workbook.xlsx) contains seven worksheets for reviewing delivery performance.

| Worksheet | Purpose |
|---|---|
| Overview | Delivery KPIs and merchandise value |
| Lane data | Monthly shipping route data |
| Lane scorecard | Route performance and benchmark comparisons |
| Month x lane | Monthly late-delivery rates by route |
| States | State-level delivery performance |
| Monthly trend | Historical order and delivery trends |
| This week | Selected reporting-week metrics |

The workbook uses Excel formulas, SUMIFS, conditional formatting, charts and structured analytical tables. Python generates the workbook from the calculated results.

## Reporting Automation

The reporting scripts generate an Excel workbook, PDF business memo, HTML weekly report, charts and analytical tables for a selected historical reporting week, with an email-ready brief.

### Weekly alert rules

A cross-state shipping route qualifies for escalation when:

- At least 50 deliveries were completed during the week.
- At least 15 deliveries were late.
- Its late-delivery rate was at least twice the historical same-state benchmark.
- The conditions were met for two consecutive weeks.

An alert is generated when the conditions are met for the second consecutive week. No additional alert is generated while the same qualifying streak continues.

Historical benchmarks use information available before the reporting week to avoid using future observations.

### Historical alert backtesting

The original and revised alert rules were evaluated across 42 historical weeks.

| Metric | Original rule | Revised rule |
|---|---:|---:|
| Weeks evaluated | 42 | 42 |
| Weeks with flags or alerts | 34 | 5 |
| Weeks without flags or alerts | 8 | 37 |

The revised rule generated six route alerts across five weeks.

This reduced the frequency of operational review flags. The consecutive-week rule introduces a detection delay and can miss isolated spikes. Alert accuracy and false-positive rates cannot be established without independently labelled delivery incidents.

[Backtesting results](analysis/weekly_alert_backtest.csv)

### Sample weekly report

Reporting week: **12–18 March 2018**

| Metric | Result |
|---|---:|
| Completed deliveries | 1,471 |
| Late deliveries | 182 |
| Weekly late-delivery rate | 12.37% |
| Historical same-state benchmark | 3.48% |
| New route alerts | 1 |
| Alerted shipping route | SP → RJ |
| Completed deliveries on alerted route | 93 |
| Late deliveries on alerted route | 41 |
| Route late-delivery rate | 44.09% |

### Report outputs

- [Business insight memo — PDF](report/01_insight_memo.pdf)
- [Operations workbook — Excel](report/operations_workbook.xlsx)
- [Weekly delivery brief — HTML](report/weekly_brief.html)
- [Analytical charts](report/figures/)
- [Supporting analytical tables](report/tables/)

The email automation script prepares weekly alerts with PDF and Excel attachments. Email preview generation was tested locally.

GitHub Actions workflows run automated Python tests and generate historical reports on manual request. Both workflows passed on GitHub on 30 November 2026: the CI tests completed in 43 seconds and the report workflow completed in 32 seconds. The CI workflow skips PostgreSQL-dependent tests; the full 35-test suite passed locally with PostgreSQL. Actual SMTP delivery has not been tested.

## Project Structure

```text
delivery-performance-analytics/
├── .github/
│   └── workflows/
├── analysis/
│   ├── 01_late_delivery_overview.ipynb
│   ├── 02_lane_prioritization.ipynb
│   ├── 03_delivery_time_and_sellers.ipynb
│   ├── 04_reviews_and_order_status.ipynb
│   └── weekly_alert_backtest.csv
├── automation/
│   ├── backtest.py
│   ├── send_brief.py
│   └── weekly_report.py
├── data/
│   ├── raw/
│   └── prepared/
├── report/
│   ├── figures/
│   ├── tables/
│   ├── 01_insight_memo.pdf
│   ├── operations_workbook.xlsx
│   └── weekly_brief.html
├── scripts/
├── sql/
│   ├── 01_staging/
│   ├── 02_cleaning/
│   ├── 03_marts/
│   ├── 04_analysis/
│   └── 05_quality/
├── tests/
├── .gitattributes
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## Testing and Validation

The complete automated test suite passed locally, including PostgreSQL validation.

```text
35 passed in 76.29s
```

Validation covers:

- Data quality and merchandise value reconciliation
- Delivery KPI calculations
- Historical benchmark calculations
- Alert timing and escalation conditions
- Delay-period analysis
- Python and PostgreSQL result consistency
- Excel formulas and missing-value handling
- Report generation

## Tools and Technologies

| Tool | Application |
|---|---|
| Python | Data preparation, analysis and report automation |
| Pandas | Data cleaning, joins, grouping and transformation |
| NumPy | Numerical calculations and distance estimation |
| PostgreSQL | Analytical queries and data reconciliation |
| Excel | Operational reporting, formulas and charts |
| Jupyter Notebook | Exploratory and statistical analysis |
| Matplotlib | Data visualisation |
| XlsxWriter | Automated Excel workbook generation |
| ReportLab | PDF business memo generation |
| Pytest | Automated testing |
| GitHub Actions | Python test and historical report workflows |

## Limitations

- The dataset contains historical records from 2016–2018 and does not represent current delivery performance.
- Estimated shipping distances are straight-line distances, not actual road or carrier-route distances.
- Multi-seller orders cannot always be assigned to a single seller-to-customer shipping route.
- Merchandise value represents item prices excluding freight charges. Merchandise value associated with late deliveries is not a confirmed financial loss.
- Excess late deliveries are benchmark-based estimates, not proven preventable delays or achieved business savings.
- Carrier handoff timestamps identify where additional time occurred but do not establish the cause of delays.
- Customer review comparisons identify associations rather than causal relationships.
- Weekly alerts monitor completed deliveries and are not predictions of future delivery delays.

## Data Attribution

This is an independent portfolio project based on the publicly available Brazilian E-Commerce Public Dataset by Olist.

The original dataset is credited to Olist and distributed under the CC BY-NC-SA 4.0 licence. Prepared datasets contain modifications derived from the original data and remain subject to the applicable licence conditions.

The project code is licensed under the [MIT License](LICENSE). The original Olist dataset and its prepared derivatives remain subject to [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), including attribution, noncommercial and share-alike conditions.

This project was not commissioned by or developed in partnership with Olist.

## How to Run the Project

The project was developed and tested using Python 3.10.8, PostgreSQL 18.4 and VS Code on Windows.

### 1. Install dependencies

Run the following commands from the project directory using PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Prepare the dataset

Download the original nine CSV files from Kaggle and extract them into `data/raw/`.

Generate the prepared datasets:

```powershell
python -m scripts.prepare_olist --raw data/raw --out data/prepared
```

This regenerates the prepared CSV files. Skip this step if the prepared datasets are already available and do not need updating.

### 3. Generate weekly reports

```powershell
python -m automation.weekly_report --week 2018-03-12 --out report/runs/sample
```

The output directory must not already exist.

### 4. Run PostgreSQL analysis

Create a dedicated PostgreSQL database named `olist_delivery`.

Set the database connection URL in the current PowerShell session without storing the password in project files.

```powershell
$password = Read-Host "Enter PostgreSQL password" -AsSecureString
$plain = [System.Net.NetworkCredential]::new("", $password).Password
$encoded = [uri]::EscapeDataString($plain)
$env:DATABASE_URL = "postgresql://postgres:${encoded}@localhost:5432/olist_delivery"
Remove-Variable password, plain, encoded
```

Generate reports and execute the SQL queries:

```powershell
python -m automation.weekly_report --week 2018-03-12 --out report/runs/sql_review --postgres
```

Use a dedicated project database because the database preparation process rebuilds project tables.

### 5. Run historical alert backtesting

```powershell
python -m automation.backtest
```

The results are saved to `analysis/weekly_alert_backtest.csv`.

### 6. Generate an email preview

```powershell
python -m automation.send_brief report/runs/sample --preview report/runs/sample/weekly_email.eml
```

Preview mode does not send an email or require SMTP credentials.

### 7. Run Jupyter notebooks

Install the notebook kernel if required:

```powershell
python -m pip install ipykernel
```

Open the notebooks in VS Code with the Jupyter extension and select the project virtual environment as the kernel.

### 8. Run automated tests

For Python tests:

```powershell
python -m pytest -q
```

For the complete test suite, including PostgreSQL validation, configure `DATABASE_URL` and run:

```powershell
$env:RUN_DB_TESTS = "1"
python -m pytest -q
```
