CREATE SCHEMA IF NOT EXISTS clean;
CREATE SCHEMA IF NOT EXISTS mart;

CREATE TABLE IF NOT EXISTS clean.requests (
    unique_key text PRIMARY KEY,
    created_date timestamp,
    closed_date timestamp,
    due_date timestamp,
    resolution_action_updated_date timestamp,
    agency text,
    agency_name text,
    complaint_type text,
    descriptor text,
    location_type text,
    incident_zip text,
    city text,
    borough text,
    community_board text,
    council_district text,
    police_precinct text,
    open_data_channel_type text,
    status text,
    resolution_description text,
    latitude double precision,
    longitude double precision,
    is_invalid_closed_date boolean,
    is_closed boolean,
    status_conflict boolean,
    has_coordinates boolean,
    valid_resolution boolean,
    resolution_days double precision,
    is_within_7_days boolean,
    created_day date,
    created_month text,
    created_dow text,
    created_hour integer,
    loaded_at timestamp DEFAULT now()
);

CREATE INDEX IF NOT EXISTS is_requests_created_date ON clean.requests (created_date);
CREATE INDEX IF NOT EXISTS ix_requests_agency       ON clean.requests (agency);
CREATE INDEX IF NOT EXISTS ix_requests_borough      ON clean.requests (borough);
CREATE INDEX IF NOT EXISTS ix_requests_complaint    ON clean.requests (complaint_type);
CREATE INDEX IF NOT EXISTS ix_requests_status       ON clean.requests (status);

-- Pipeline monitoring: one row per load
CREATE TABLE IF NOT EXISTS clean.etl_runs (
    run_id serial PRIMARY KEY,
    run_at timestamp DEFAULT now(),
    rows_in_file integer,
    rows_in_table integer
);

-- ---------- Marts (views for BI tools and the API) ----------
CREATE OR REPLACE VIEW mart.daily_requests AS
SELECT
    created_day,
    COUNT(*) AS requests,
    COUNT(*) FILTER(WHERE is_closed) AS closed_requests,
    ROUND(AVG(resolution_days):: numeric, 2) AS avg_resolution_days,
    ROUND(100.0 * COUNT(*) FILTER(WHERE is_within_7_days) / NULLIF(COUNT(*) FILTER(WHERE valid_resolution), 0), 1) AS sla_7_days_pct
FROM clean.requests
GROUP BY created_day;

CREATE OR REPLACE VIEW mart.complaint_summary AS
SELECT
    created_month,
    borough,
    agency,
    complaint_type,
    COUNT(*) AS requests,
    ROUND(AVG(resolution_days):: numeric, 2) AS avg_resolution_days
FROM clean.requests
GROUP BY created_month, borough, agency, complaint_type;

