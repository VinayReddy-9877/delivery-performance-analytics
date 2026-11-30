-- Comparing the frequency and severity of delivery delays by state.

WITH delivery_delays AS (
    SELECT
        customer_state,
        delivered_at::DATE - estimated_date AS delay_days
    FROM analytics.fact_orders
    WHERE delivered_at IS NOT NULL
        AND estimated_date IS NOT NULL
)

SELECT
    customer_state,
    COUNT(*) AS assessed_orders,
    COUNT(*) FILTER (WHERE delay_days > 0) AS late_orders,

    COUNT(*) FILTER (
        WHERE delay_days BETWEEN 1 AND 3
    ) AS late_1_to_3_days,

    COUNT(*) FILTER (
        WHERE delay_days BETWEEN 4 AND 9
    ) AS late_4_to_9_days,

    COUNT(*) FILTER (
        WHERE delay_days >= 10
    ) AS late_10_plus_days,

    ROUND(
        COUNT(*) FILTER (WHERE delay_days > 0)::NUMERIC
        / COUNT(*), 4
    ) AS late_rate,

    ROUND(
        COUNT(*) FILTER (WHERE delay_days >= 10)::NUMERIC
        / NULLIF(COUNT(*) FILTER (WHERE delay_days > 0), 0), 4
    ) AS long_miss_share_of_late

FROM delivery_delays
GROUP BY customer_state
HAVING COUNT(*) >= 150
ORDER BY late_rate DESC;


