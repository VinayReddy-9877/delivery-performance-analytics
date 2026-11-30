-- Comparing same-state and cross-state delivery performance.
-- Include assessed orders with a single seller and known states.

WITH routes AS (
    SELECT
        CASE
            WHEN seller_state = customer_state THEN 'same_state'
            ELSE 'cross_state'
        END AS lane,
        is_late
    FROM analytics.fact_orders
    WHERE is_late IS NOT NULL
        AND distinct_sellers = 1
        AND seller_state <> 'Unknown'
        AND customer_state IS NOT NULL
)

SELECT
    lane,
    COUNT(*) AS assessed,
    ROUND(AVG(is_late::NUMERIC), 4) AS late_rate,
    COUNT(*) FILTER (WHERE is_late = 1) AS late_orders
FROM routes
GROUP BY lane
ORDER BY lane;

