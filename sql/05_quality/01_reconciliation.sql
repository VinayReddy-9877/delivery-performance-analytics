-- Checking order uniqueness and reconcile merchandise values.

SELECT
    COUNT(*) AS fact_orders,

    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_orders,

    COUNT(*) FILTER (
        WHERE gmv IS NULL
            OR item_gmv IS NULL
            OR ABS(gmv - item_gmv) > 0.01
    ) AS failed_item_reconciliations,

    ROUND(
        COALESCE(SUM(gmv - item_gmv), 0), 2
    ) AS total_difference_brl

FROM analytics.fact_orders;

