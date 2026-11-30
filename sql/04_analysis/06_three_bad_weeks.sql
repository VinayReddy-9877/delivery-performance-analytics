-- Finding sellers with three or more consecutive high-delay weeks.
-- Count each order once per participating seller.

WITH seller_orders AS (
    SELECT DISTINCT
        order_id,
        seller_id
    FROM analytics.clean_items
),

weekly AS (
    SELECT
        s.seller_id,
        DATE_TRUNC('week', o.delivered_at)::DATE AS week,
        COUNT(*) AS deliveries,
        AVG(o.is_late::NUMERIC) AS late_rate
    FROM seller_orders AS s
    JOIN analytics.fact_orders AS o
        ON s.order_id = o.order_id
    WHERE o.delivered_at IS NOT NULL
        AND o.is_late IS NOT NULL
    GROUP BY 1, 2
),

bad_weeks AS (
    SELECT
        seller_id,
        week
    FROM weekly
    WHERE deliveries >= 3
        AND late_rate >= 0.15
),

streaks AS (
    SELECT
        seller_id,
        week,
        week - ROW_NUMBER() OVER (
            PARTITION BY seller_id
            ORDER BY week
        )::INT * 7 AS group_key
    FROM bad_weeks
)

SELECT
    seller_id,
    MIN(week) AS first_bad_week,
    MAX(week) AS last_bad_week,
    COUNT(*) AS consecutive_bad_weeks
FROM streaks
GROUP BY seller_id, group_key
HAVING COUNT(*) >= 3
ORDER BY consecutive_bad_weeks DESC, seller_id;

