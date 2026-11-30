-- Comparing late deliveries and merchandise exposure by customer state.
-- Include states with at least 150 assessed orders.

SELECT
    customer_state,
    COUNT(is_late) AS assessed,
    COUNT(*) FILTER (WHERE is_late = 1) AS late_orders,
    ROUND(AVG(is_late::NUMERIC), 4) AS late_rate,
    ROUND(
        COALESCE(SUM(gmv) FILTER (WHERE is_late = 1), 0), 2
    ) AS late_gmv_brl
FROM analytics.fact_orders
GROUP BY customer_state
HAVING COUNT(is_late) >= 150
ORDER BY late_gmv_brl DESC;

