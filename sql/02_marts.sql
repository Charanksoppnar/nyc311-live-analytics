CREATE OR REPLACE VIEW mart.agency_performance AS
SELECT
    agency,
    MAX(agency_name)                                    AS agency_name,
    COUNT(*)                                            AS requests,
    COUNT(*) FILTER (WHERE NOT is_closed)               AS open_backlog,
    ROUND(AVG(resolution_days)::numeric, 2)             AS avg_resolution_days,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_within_7_days)
          / NULLIF(COUNT(*) FILTER (WHERE valid_resolution), 0), 1) AS sla_7d_pct,
    COUNT(*) FILTER (WHERE status_conflict)             AS status_conflicts
FROM clean.requests
GROUP BY agency;