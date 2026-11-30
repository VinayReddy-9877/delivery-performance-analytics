-- Aggregate item prices before joining to orders.

DROP TABLE IF EXISTS analytics.fact_orders CASCADE;

CREATE TABLE analytics.fact_orders AS

WITH item_totals AS (
    SELECT
        order_id,
        COUNT(*) AS item_count,
        COUNT(DISTINCT seller_id) AS distinct_sellers,
        SUM(price) AS item_gmv
    FROM analytics.clean_items
    GROUP BY order_id
)

SELECT
    o.*,
    i.item_count,
    i.distinct_sellers,
    i.item_gmv
FROM analytics.clean_orders AS o
INNER JOIN item_totals AS i
    ON o.order_id = i.order_id;


-- Maintain one row per order.

ALTER TABLE analytics.fact_orders
ADD PRIMARY KEY (order_id);

