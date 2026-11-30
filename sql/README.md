# SQL questions

The scripts run on PostgreSQL 16. The loader creates staging views, clean views, `analytics.fact_orders`, and `analytics.seller_scorecard`, then executes the available business queries and the reconciliation check. Use a dedicated project database; the loader replaces its raw and analytics objects.

| Business question | SQL technique | File |
|---|---|---|
| How did order value change month to month? | `LAG`, contiguous months, minimum sample | `04_analysis/01_monthly_growth.sql` |
| Which customer states have the most late-order merchandise? | filtered aggregation | `04_analysis/02_late_value_by_state.sql` |
| Is cross-state delivery more vulnerable? | conditional grouping, single-seller filter | `04_analysis/03_cross_state.sql` |
| Which top sellers entered or exited? | window ranking and `FULL JOIN` | `04_analysis/04_monthly_seller_rank.sql` |
| How did seller performance evolve? | 30-day window over delivery date | `04_analysis/05_seller_rolling_30d.sql` |
| Which sellers had three consecutive bad weeks? | gaps-and-islands | `04_analysis/06_three_bad_weeks.sql` |
| Where is the long delivery-time tail? | `PERCENTILE_CONT` | `04_analysis/07_delivery_percentiles.sql` |
| How many orders missed by 1–3, 4–9, and 10+ days? | date arithmetic, conditional aggregates | `04_analysis/08_late_miss_severity.sql` |
| Which lane/month has the greatest excess against the same-state rate? | CTE benchmark, grouped comparison | `04_analysis/09_lane_excess_by_month.sql` |

| What are the overall delivery KPIs? | `COUNT`, `FILTER`, `NULLIF` | `04_analysis/10_delivery_kpis.sql` |
| When did the priority lane deteriorate? | CTEs, gaps-and-islands, conditional aggregation | `04_analysis/11_lane_delay_episode.sql` |
| Does distance explain the lane gap? | `CASE`, grouped benchmarks, `LEFT JOIN` | `04_analysis/12_distance_adjusted_benchmark.sql` |
| How concentrated are late orders among sellers? | `ROW_NUMBER`, cumulative `SUM OVER` | `04_analysis/13_seller_concentration.sql` |
| Did handling or transit time increase? | date arithmetic, conditional averages | `04_analysis/14_carrier_handoff.sql` |
| How do review scores vary with delay? | pre-aggregation, `LEFT JOIN`, window baseline | `04_analysis/15_review_scores_by_delay.sql` |
| How many orders were cancelled or undelivered? | status aggregation, window total | `04_analysis/16_order_status.sql` |

Queries 14–16 use original CSV columns from `data/raw/`, which the loader imports when available. Otherwise those queries are explicitly skipped. Queries 1–13 use the prepared extract. Run the numbered files individually in pgAdmin after the loader creates the tables; each file returns one result set.

`05_quality/01_reconciliation.sql` checks fact-row uniqueness and merchandise allocation.

Create a local PostgreSQL database (for example, `olist`). The report command loads the CSVs and executes every SQL file. In PowerShell, set your own connection string:

```powershell
$env:DATABASE_URL="postgresql://olist:YOUR_PASSWORD@localhost:5432/olist"
.\.venv\Scripts\python.exe -m automation.weekly_report --postgres --out report/runs/sql-check
```
