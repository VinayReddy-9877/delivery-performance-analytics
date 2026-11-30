-- Converting item columns to the required data types.
-- Each row represents one item within an order.

CREATE OR REPLACE VIEW analytics.stg_items AS

SELECT
    order_id,
    NULLIF(order_item_id, '')::INT AS order_item_id,
    seller_id,
    COALESCE(NULLIF(category, ''), 'Unknown') AS category,
    NULLIF(price, '')::NUMERIC(14, 2) AS price
FROM raw.order_items;


