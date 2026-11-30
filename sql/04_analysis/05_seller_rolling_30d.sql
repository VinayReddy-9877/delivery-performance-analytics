-- Calculating each seller's rolling 30-day delivery performance.
-- Count each order once per participating seller.

WITH seller_orders AS (
    SELECT DISTINCT
        order_id,
        seller_id
    FROM analytics.clean_items
),

daily AS (
    SELECT
        s.seller_id,
        o.delivered_at::DATE AS delivery_day,
        COUNT(*) AS deliveries,
        SUM(o.is_late) AS late_deliveries
    FROM seller_orders AS s
    JOIN analytics.fact_orders AS o
        ON s.order_id = o.order_id
    WHERE o.delivered_at IS NOT NULL
        AND o.is_late IS NOT NULL
    GROUP BY 1, 2
),

rolling AS (
    SELECT
        seller_id,
        delivery_day,
        deliveries,
        SUM(deliveries) OVER w AS deliveries_30d,
        SUM(late_deliveries) OVER w AS late_deliveries_30d
    FROM daily
    WINDOW w AS (
        PARTITION BY seller_id
        ORDER BY delivery_day::TIMESTAMP
        RANGE BETWEEN INTERVAL '29 days' PRECEDING
            AND CURRENT ROW
    )
)

SELECT
    seller_id,
    delivery_day,
    deliveries,
    deliveries_30d,
    late_deliveries_30d,
    ROUND(
        late_deliveries_30d * 1.0 / NULLIF(deliveries_30d, 0), 4
    ) AS late_rate_30d
FROM rolling
ORDER BY seller_id, delivery_day;

