-- Comparing the priority lane with other lanes in similar distance ranges.
-- Distance is estimated from ZIP coordinates, not actual travel distance.

WITH eligible AS (
    SELECT
        seller_state,
        customer_state,
        is_late,
        distance_km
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

distance_bands AS (
    SELECT
        e.*,
        (
            e.seller_state = p.seller_state
            AND e.customer_state = p.customer_state
        ) AS is_focus,
        CASE
            WHEN distance_km IS NULL OR distance_km < 0 THEN NULL
            WHEN distance_km <= 100 THEN 1
            WHEN distance_km <= 250 THEN 2
            WHEN distance_km <= 500 THEN 3
            WHEN distance_km <= 750 THEN 4
            WHEN distance_km <= 1000 THEN 5
            WHEN distance_km <= 1500 THEN 6
            WHEN distance_km <= 2000 THEN 7
            WHEN distance_km <= 3000 THEN 8
            ELSE 9
        END AS distance_band
    FROM eligible AS e
    CROSS JOIN priority AS p
),

reference_rates AS (
    SELECT
        distance_band,
        AVG(is_late::NUMERIC) AS reference_rate
    FROM distance_bands
    WHERE NOT is_focus
        AND distance_band IS NOT NULL
    GROUP BY distance_band
)

SELECT
    d.seller_state,
    d.customer_state,
    COUNT(*) AS focus_orders,
    COUNT(r.reference_rate) AS matched_orders,
    COUNT(*) - COUNT(r.reference_rate) AS excluded_orders,

    SUM(d.is_late) FILTER (
        WHERE r.reference_rate IS NOT NULL
    ) AS matched_late_orders,

    ROUND(SUM(r.reference_rate), 2) AS expected_late_orders,

    ROUND(
        SUM(d.is_late) FILTER (
            WHERE r.reference_rate IS NOT NULL
        ) - SUM(r.reference_rate), 2
    ) AS distance_adjusted_excess,

    ROUND(
        SUM(d.is_late) FILTER (
            WHERE r.reference_rate IS NOT NULL
        ) - COUNT(r.reference_rate) * b.baseline_rate, 2
    ) AS unadjusted_matched_excess

FROM distance_bands AS d
LEFT JOIN reference_rates AS r
    ON d.distance_band = r.distance_band
CROSS JOIN benchmark AS b
WHERE d.is_focus
GROUP BY d.seller_state, d.customer_state, b.baseline_rate;


