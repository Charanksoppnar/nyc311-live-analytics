-- Step 7: business analysis. Run via: python -m src.export_queries

-- name: monthly_trend
WITH m AS (
    SELECT created_month, COUNT(*) AS requests
    FROM clean.requests
    GROUP BY created_month
)
SELECT
    created_month,
    requests,
    LAG(requests) OVER (ORDER BY created_month) AS prev_month,
    ROUND(100.0 * (requests - LAG(requests) OVER (ORDER BY created_month))
          / NULLIF(LAG(requests) OVER (ORDER BY created_month), 0), 1) AS mom_growth_pct
FROM m
ORDER BY created_month;

-- name: top_complaints
SELECT
    complaint_type,
    COUNT(*) AS requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
    ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY COUNT(*) DESC, complaint_type)
          / SUM(COUNT(*)) OVER (), 1) AS cumulative_pct
FROM clean.requests
GROUP BY complaint_type
ORDER BY requests DESC
LIMIT 15;

-- name: borough_performance
SELECT
    borough,
    COUNT(*) AS requests,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct,
    COUNT(*) FILTER (WHERE NOT is_closed) AS open_backlog,
    ROUND(AVG(resolution_days)::numeric, 2) AS avg_resolution_days,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_within_7_days)
          / NULLIF(COUNT(*) FILTER (WHERE valid_resolution), 0), 1) AS sla_7d_pct
FROM clean.requests
GROUP BY borough
ORDER BY requests DESC;

-- name: agency_ranking
WITH a AS (
    SELECT
        agency,
        COUNT(*) FILTER (WHERE valid_resolution) AS closed_valid,
        AVG(resolution_days) AS avg_days,
        percentile_cont(0.5) WITHIN GROUP (ORDER BY resolution_days) AS median_days
    FROM clean.requests
    GROUP BY agency
)
SELECT
    agency,
    closed_valid,
    ROUND(avg_days::numeric, 2) AS avg_days,
    ROUND(median_days::numeric, 2) AS median_days,
    RANK() OVER (ORDER BY avg_days DESC) AS slowest_rank
FROM a
WHERE closed_valid >= 100
ORDER BY slowest_rank;

-- name: backlog_age
WITH o AS (
    SELECT
        agency,
        EXTRACT(EPOCH FROM ((now() AT TIME ZONE 'America/New_York') - created_date)) / 86400 AS age_days
    FROM clean.requests
    WHERE NOT is_closed
)
SELECT
    agency,
    COUNT(*) AS open_requests,
    COUNT(*) FILTER (WHERE age_days < 3) AS age_0_2d,
    COUNT(*) FILTER (WHERE age_days >= 3 AND age_days < 8) AS age_3_7d,
    COUNT(*) FILTER (WHERE age_days >= 8 AND age_days < 31) AS age_8_30d,
    COUNT(*) FILTER (WHERE age_days >= 31) AS age_over_30d,
    ROUND(AVG(age_days)::numeric, 1) AS avg_age_days
FROM o
GROUP BY agency
ORDER BY open_requests DESC;

-- name: hour_dow_heatmap
SELECT
    created_dow,
    EXTRACT(ISODOW FROM created_date)::int AS dow_num,
    created_hour,
    COUNT(*) AS requests
FROM clean.requests
GROUP BY created_dow, dow_num, created_hour
ORDER BY dow_num, created_hour;

-- name: top_complaints_per_borough
WITH c AS (
    SELECT borough, complaint_type, COUNT(*) AS requests
    FROM clean.requests
    GROUP BY borough, complaint_type
),
r AS (
    SELECT
        borough,
        complaint_type,
        requests,
        ROW_NUMBER() OVER (PARTITION BY borough ORDER BY requests DESC) AS rn,
        ROUND(100.0 * requests / SUM(requests) OVER (PARTITION BY borough), 1) AS share_pct
    FROM c
)
SELECT borough, rn AS rank_in_borough, complaint_type, requests, share_pct
FROM r
WHERE rn <= 3
ORDER BY borough, rn;

-- name: daily_moving_avg
SELECT
    created_day,
    requests,
    ROUND(AVG(requests) OVER (ORDER BY created_day
                              ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS moving_avg_3d
FROM mart.daily_requests
ORDER BY created_day;

-- name: agency_top_complaint
WITH ac AS (
    SELECT
        agency,
        complaint_type,
        COUNT(*) AS n,
        ROW_NUMBER() OVER (PARTITION BY agency ORDER BY COUNT(*) DESC) AS rn
    FROM clean.requests
    GROUP BY agency, complaint_type
)
SELECT
    p.agency,
    p.agency_name,
    p.requests,
    p.open_backlog,
    ac.complaint_type AS top_complaint,
    ac.n AS top_complaint_requests
FROM mart.agency_performance p
JOIN ac ON ac.agency = p.agency AND ac.rn = 1
ORDER BY p.requests DESC
LIMIT 10;

-- name: quality_summary
SELECT
    COUNT(*) AS total_requests,
    COUNT(*) FILTER (WHERE valid_resolution) AS valid_resolution_rows,
    COUNT(*) FILTER (WHERE status_conflict) AS status_conflicts,
    COUNT(*) FILTER (WHERE is_invalid_closed_date) AS invalid_closed_dates,
    COUNT(*) FILTER (WHERE NOT has_coordinates) AS missing_coordinates
FROM clean.requests;