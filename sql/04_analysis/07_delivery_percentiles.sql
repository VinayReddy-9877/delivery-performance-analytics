-- Comparing median and 90th percentile delivery times by state.

WITH delivery_times AS (
    SELECT
        customer_state,
        EXTRACT(EPOCH FROM (delivered_at - purchase_at)) / 86400
            AS delivery_days
    FROM analytics.fact_orders
    WHERE delivered_at IS NOT NULL
)

SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY delivery_days
        )::NUMERIC, 2
    ) AS median_days,
    ROUND(
        PERCENTILE_CONT(0.9) WITHIN GROUP (
            ORDER BY delivery_days
        )::NUMERIC, 2
    ) AS p90_days
FROM delivery_times
GROUP BY customer_state
ORDER BY p90_days DESC;

