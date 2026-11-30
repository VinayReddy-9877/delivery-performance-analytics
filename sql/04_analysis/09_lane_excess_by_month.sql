-- Comparing monthly shipping lane performance against the same-state late rate.

WITH eligible_orders AS (
    SELECT
        seller_state,
        customer_state,
        purchase_at,
        is_late,
        gmv
    FROM analytics.fact_orders
    WHERE is_late IS NOT NULL
        AND distinct_sellers = 1
        AND seller_state <> 'Unknown'
        AND customer_state IS NOT NULL
),

benchmark AS (
    SELECT
        AVG(is_late::NUMERIC) AS baseline_rate
    FROM eligible_orders
    WHERE seller_state = customer_state
),

lane_month AS (
    SELECT
        seller_state,
        customer_state,
        DATE_TRUNC('month', purchase_at)::DATE AS purchase_month,
        COUNT(*) AS assessed_orders,
        SUM(is_late) AS late_orders,
        COALESCE(
            SUM(gmv) FILTER (WHERE is_late = 1), 0
        ) AS late_gmv_brl
    FROM eligible_orders
    GROUP BY 1, 2, 3
    HAVING COUNT(*) >= 30
)

SELECT
    seller_state,
    customer_state,
    purchase_month,
    assessed_orders,
    late_orders,
    late_gmv_brl,
    ROUND(late_orders::NUMERIC / assessed_orders, 4) AS late_rate,
    ROUND(assessed_orders * baseline_rate, 1) AS benchmark_late_orders,
    ROUND(late_orders - assessed_orders * baseline_rate, 1) AS excess_vs_benchmark
FROM lane_month
CROSS JOIN benchmark
ORDER BY excess_vs_benchmark DESC, assessed_orders DESC;

