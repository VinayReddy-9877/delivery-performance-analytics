-- Checking how late orders are distributed across sellers on the priority lane.

WITH eligible AS (
    SELECT
        seller_id,
        seller_state,
        customer_state,
        is_late
    FROM analytics.fact_orders
    WHERE distinct_sellers = 1
        AND is_late IS NOT NULL
        AND seller_state <> 'Unknown'
        AND customer_state IS NOT NULL
),

benchmark AS (
    SELECT AVG(is_late::NUMERIC) AS baseline_rate
    FROM eligible
    WHERE seller_state = customer_state
),

priority AS (
    SELECT
        seller_state,
        customer_state
    FROM eligible
    CROSS JOIN benchmark
    GROUP BY seller_state, customer_state, baseline_rate
    ORDER BY
        SUM(is_late) - COUNT(*) * baseline_rate DESC,
        seller_state,
        customer_state
    LIMIT 1
),

sellers AS (
    SELECT
        seller_id,
        COUNT(*) AS orders,
        SUM(is_late) AS late_orders
    FROM eligible
    JOIN priority
        USING (seller_state, customer_state)
    GROUP BY seller_id
),

ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER w AS seller_rank,
        SUM(late_orders) OVER () AS total_late_orders,
        COUNT(*) OVER () AS seller_count,
        SUM(late_orders) OVER (
            w ROWS UNBOUNDED PRECEDING
        ) AS cumulative_late_orders
    FROM sellers
    WINDOW w AS (ORDER BY late_orders DESC, seller_id)
)

SELECT
    seller_rank,
    seller_id,
    orders,
    late_orders,
    ROUND(
        100.0 * late_orders / NULLIF(orders, 0), 2
    ) AS seller_late_rate_pct,
    ROUND(
        100.0 * late_orders / NULLIF(total_late_orders, 0), 2
    ) AS share_of_lane_late_pct,
    ROUND(
        100.0 * cumulative_late_orders
        / NULLIF(total_late_orders, 0), 2
    ) AS cumulative_share_pct,
    seller_count
FROM ranked
WHERE seller_rank <= 20
ORDER BY seller_rank;


