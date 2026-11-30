-- Monthly merchandise value and month-over-month growth.

WITH monthly AS (
    SELECT
        DATE_TRUNC('month', purchase_at)::DATE AS month,
        COUNT(*) AS orders,
        SUM(gmv) AS merchandise_gmv,
        AVG(is_late::NUMERIC) AS late_rate
    FROM analytics.fact_orders
    GROUP BY 1
),

previous_month AS (
    SELECT
        *,
        LAG(month) OVER w AS prior_month,
        LAG(orders) OVER w AS prior_orders,
        LAG(merchandise_gmv) OVER w AS prior_gmv
    FROM monthly
    WINDOW w AS (ORDER BY month)
)

SELECT
    month,
    orders,
    merchandise_gmv,
    ROUND(late_rate, 4) AS late_rate,
    CASE
        WHEN orders >= 500
            AND prior_orders >= 500
            AND prior_month = month - INTERVAL '1 month'
        THEN ROUND(
            (merchandise_gmv - prior_gmv) * 100
            / NULLIF(prior_gmv, 0), 2
        )
    END AS mom_gmv_pct
FROM previous_month
ORDER BY month;


