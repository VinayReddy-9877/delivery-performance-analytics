-- Tracking sellers entering or leaving the monthly top 20 by GMV.

WITH monthly_sales AS (
    SELECT
        DATE_TRUNC('month', o.purchase_at)::DATE AS month,
        i.seller_id,
        SUM(i.price) AS gmv
    FROM analytics.clean_items AS i
    JOIN analytics.fact_orders AS o
        ON i.order_id = o.order_id
    WHERE i.seller_id IS NOT NULL
    GROUP BY 1, 2
),

ranked AS (
    SELECT
        month,
        seller_id,
        ROW_NUMBER() OVER (
            PARTITION BY month
            ORDER BY gmv DESC, seller_id
        ) AS position
    FROM monthly_sales
),

top20 AS (
    SELECT month, seller_id, position
    FROM ranked
    WHERE position <= 20
),

changes AS (
    SELECT
        COALESCE(c.month, p.month + INTERVAL '1 month')::DATE AS month,
        COALESCE(c.seller_id, p.seller_id) AS seller_id,
        p.position AS prior_position,
        c.position AS current_position,
        CASE
            WHEN p.seller_id IS NULL THEN 'ENTERED'
            WHEN c.seller_id IS NULL THEN 'EXITED'
            ELSE 'STAYED'
        END AS movement
    FROM top20 AS c
    FULL OUTER JOIN top20 AS p
        ON c.seller_id = p.seller_id
        AND c.month = p.month + INTERVAL '1 month'
),

observed_months AS (
    SELECT DISTINCT month
    FROM monthly_sales
)

SELECT
    c.month,
    c.seller_id,
    c.prior_position,
    c.current_position,
    c.movement
FROM changes AS c
JOIN observed_months AS curr
    ON c.month = curr.month
JOIN observed_months AS prev
    ON prev.month = c.month - INTERVAL '1 month'
WHERE c.movement <> 'STAYED'
ORDER BY c.month, c.movement, c.seller_id;

