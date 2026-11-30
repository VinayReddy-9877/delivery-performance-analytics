-- Finding the main delay period on the lane with the most excess late orders.

WITH eligible AS (
    SELECT *
    FROM analytics.fact_orders
    WHERE is_late IS NOT NULL
        AND distinct_sellers = 1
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
        customer_state,
        SUM(is_late) - COUNT(*) * baseline_rate AS excess_late
    FROM eligible
    CROSS JOIN benchmark
    GROUP BY seller_state, customer_state, baseline_rate
    ORDER BY excess_late DESC, seller_state, customer_state
    LIMIT 1
),

focus AS (
    SELECT
        e.*,
        DATE_TRUNC('month', purchase_at)::DATE AS month
    FROM eligible AS e
    JOIN priority AS p
        USING (seller_state, customer_state)
),

monthly AS (
    SELECT
        month,
        COUNT(*) AS orders,
        SUM(is_late) AS late_orders,
        AVG(is_late::NUMERIC) AS late_rate
    FROM focus
    GROUP BY month
),

high_months AS (
    SELECT
        month,
        late_orders - orders * baseline_rate AS excess_late
    FROM monthly
    CROSS JOIN benchmark
    WHERE orders >= 30
        AND late_rate >= 2 * baseline_rate
),

streaks AS (
    SELECT
        month,
        excess_late,
        month - ROW_NUMBER() OVER (
            ORDER BY month
        ) * INTERVAL '1 month' AS episode_key
    FROM high_months
),

episode AS (
    SELECT
        MIN(month) AS start_month,
        MAX(month) AS end_month
    FROM streaks
    GROUP BY episode_key
    ORDER BY SUM(excess_late) DESC, start_month
    LIMIT 1
),

period_summary AS (
    SELECT
        seller_state,
        customer_state,
        start_month,
        end_month,
        CASE
            WHEN month BETWEEN start_month AND end_month
            THEN 'During episode'
            ELSE 'Outside episode'
        END AS period,
        COUNT(*) AS orders,
        SUM(is_late) AS late_orders,
        AVG(is_late::NUMERIC) AS late_rate,
        AVG(
            EXTRACT(EPOCH FROM (delivered_at - purchase_at)) / 86400
        ) AS actual_days,
        AVG(
            EXTRACT(EPOCH FROM (estimated_date::TIMESTAMP - purchase_at)) / 86400
        ) AS promise_days,
        SUM(gmv) FILTER (WHERE is_late = 1) AS late_gmv_brl
    FROM focus
    CROSS JOIN episode
    GROUP BY 1, 2, 3, 4, 5
)

SELECT
    seller_state,
    customer_state,
    start_month,
    end_month,
    period,
    orders,
    late_orders,
    ROUND(late_rate * 100, 2) AS late_rate_pct,
    ROUND(actual_days::NUMERIC, 2) AS avg_actual_days,
    ROUND(promise_days::NUMERIC, 2) AS avg_promised_days,
    late_gmv_brl,
    CASE
        WHEN period = 'During episode'
        THEN ROUND(
            late_orders - orders * MAX(late_rate) FILTER (
                WHERE period = 'Outside episode'
            ) OVER (), 1
        )
    END AS excess_vs_outside_episode
FROM period_summary
ORDER BY period;


