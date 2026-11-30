-- Convert source columns to the required data types.

CREATE OR REPLACE VIEW analytics.stg_orders AS

WITH orders AS (
    SELECT
        order_id,
        customer_unique_id,
        seller_id,
        NULLIF(seller_count, '')::INT AS seller_count,
        NULLIF(order_purchase_timestamp, '')::TIMESTAMP AS purchase_at,
        NULLIF(order_delivered_customer_date, '')::TIMESTAMP AS delivered_at,
        NULLIF(order_estimated_delivery_date, '')::DATE AS estimated_date,
        customer_state,
        NULLIF(gmv, '')::NUMERIC(14, 2) AS gmv,
        NULLIF(promise_days, '')::NUMERIC AS promise_days,
        NULLIF(distance_km, '')::NUMERIC AS distance_km,
        NULLIF(earliest_deadline, '')::TIMESTAMP AS shipping_deadline,
        COALESCE(NULLIF(main_category, ''), 'Unknown') AS main_category,
        COALESCE(NULLIF(seller_state, ''), 'Unknown') AS seller_state
    FROM raw.orders_history
)

-- Orders delivered on the promised date are considered on time.

SELECT
    orders.*,
    CASE
        WHEN delivered_at IS NULL OR estimated_date IS NULL THEN NULL
        WHEN delivered_at::DATE > estimated_date THEN 1
        ELSE 0
    END AS is_late
FROM orders;

