-- Calculate overall delivery KPIs and late-order merchandise value.

SELECT
    COUNT(*) AS total_orders,
    COUNT(is_late) AS assessed_orders,
    COUNT(*) - COUNT(is_late) AS unassessed_orders,
    COUNT(*) FILTER (WHERE is_late = 1) AS late_orders,
    COUNT(*) FILTER (WHERE is_late = 0) AS on_time_orders,
    ROUND(AVG(is_late::NUMERIC) * 100, 2) AS late_rate_pct,
    SUM(gmv) AS merchandise_gmv_brl,
    COALESCE(
        SUM(gmv) FILTER (WHERE is_late = 1), 0
    ) AS late_gmv_brl
FROM analytics.fact_orders;

