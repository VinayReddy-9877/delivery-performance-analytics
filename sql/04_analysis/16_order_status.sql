-- Calculating order status distribution using the full orders dataset.

WITH status_counts AS (
    SELECT
        COALESCE(NULLIF(order_status, ''), 'unknown') AS order_status,
        COUNT(*) AS orders,
        COUNT(*) - COUNT(
            NULLIF(order_delivered_customer_date, '')
        ) AS missing_delivery_date
    FROM raw.olist_orders
    GROUP BY 1
)

SELECT
    order_status,
    orders,
    ROUND(
        100.0 * orders / NULLIF(SUM(orders) OVER (), 0), 2
    ) AS share_of_all_orders_pct,
    missing_delivery_date
FROM status_counts
ORDER BY orders DESC, order_status;

