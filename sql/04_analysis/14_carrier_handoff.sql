-- Comparing order handling and carrier transit times on the priority lane.

WITH eligible AS (
    SELECT
        order_id,
        seller_state,
        customer_state,
        purchase_at,
        delivered_at,
        estimated_date,
        is_late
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

handoff AS (
    SELECT
        e.*,
        DATE_TRUNC('month', e.purchase_at)::DATE AS purchase_month,
        NULLIF(r.order_delivered_carrier_date, '')::TIMESTAMP AS carrier_at
    FROM eligible AS e
    JOIN priority
        USING (seller_state, customer_state)
    LEFT JOIN raw.olist_orders AS r
        ON e.order_id = r.order_id
),

timeline AS (
    SELECT
        *,
        carrier_at BETWEEN purchase_at AND delivered_at AS valid_handoff,
        EXTRACT(EPOCH FROM (carrier_at - purchase_at)) / 86400
            AS handling_days,
        EXTRACT(EPOCH FROM (delivered_at - carrier_at)) / 86400
            AS transit_days,
        EXTRACT(EPOCH FROM (delivered_at - purchase_at)) / 86400
            AS actual_days,
        EXTRACT(EPOCH FROM (estimated_date::TIMESTAMP - purchase_at)) / 86400
            AS promised_days
    FROM handoff
)

SELECT
    seller_state,
    customer_state,
    purchase_month,
    COUNT(*) AS assessed_orders,
    COUNT(*) FILTER (WHERE valid_handoff) AS valid_timeline_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (WHERE valid_handoff)
        / COUNT(*), 2
    ) AS coverage_pct,

    ROUND(
        AVG(handling_days) FILTER (WHERE valid_handoff), 2
    ) AS avg_purchase_to_handoff_days,

    ROUND(
        AVG(transit_days) FILTER (WHERE valid_handoff), 2
    ) AS avg_carrier_to_customer_days,

    ROUND(
        AVG(actual_days) FILTER (WHERE valid_handoff), 2
    ) AS avg_actual_days,

    ROUND(
        AVG(promised_days) FILTER (WHERE valid_handoff), 2
    ) AS avg_promised_days

FROM timeline
GROUP BY seller_state, customer_state, purchase_month
ORDER BY purchase_month;


