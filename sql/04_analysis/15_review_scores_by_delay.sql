-- Comparing customer review scores across delivery delay groups.
-- Average multiple reviews for the same order before joining.

WITH valid_reviews AS (
    SELECT
        order_id,
        NULLIF(review_score, '')::NUMERIC AS review_score
    FROM raw.olist_reviews
    WHERE order_id IS NOT NULL
),

order_reviews AS (
    SELECT
        order_id,
        AVG(review_score) AS review_score
    FROM valid_reviews
    WHERE review_score BETWEEN 1 AND 5
    GROUP BY order_id
),

delivery_groups AS (
    SELECT
        r.review_score,
        CASE
            WHEN f.delivered_at::DATE - f.estimated_date <= 0 THEN 0
            WHEN f.delivered_at::DATE - f.estimated_date <= 3 THEN 1
            WHEN f.delivered_at::DATE - f.estimated_date <= 9 THEN 2
            ELSE 3
        END AS severity_band
    FROM analytics.fact_orders AS f
    LEFT JOIN order_reviews AS r
        ON f.order_id = r.order_id
    WHERE f.is_late IS NOT NULL
),

summary AS (
    SELECT
        severity_band,
        COUNT(*) AS assessed_orders,
        COUNT(review_score) AS reviewed_orders,
        AVG(review_score) AS avg_review_score
    FROM delivery_groups
    GROUP BY severity_band
)

SELECT
    CASE severity_band
        WHEN 0 THEN 'On time or early'
        WHEN 1 THEN '1-3 days late'
        WHEN 2 THEN '4-9 days late'
        ELSE '10+ days late'
    END AS delay_group,
    assessed_orders,
    reviewed_orders,
    ROUND(
        100.0 * reviewed_orders / NULLIF(assessed_orders, 0), 2
    ) AS review_coverage_pct,
    ROUND(avg_review_score, 2) AS avg_review_score,
    ROUND(
        avg_review_score - MAX(avg_review_score) FILTER (
            WHERE severity_band = 0
        ) OVER (), 2
    ) AS difference_vs_on_time
FROM summary
ORDER BY severity_band;

