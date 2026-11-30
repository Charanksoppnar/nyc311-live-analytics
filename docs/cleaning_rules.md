# Cleaning Rules (derived from profiling_report.md)

| # | Rule | Reason |
|---|------|--------|
| 1 | Keep latest version of each unique_key | Same request appears in several incremental runs |
| 2 | Cast created_date, closed_date, resolution_action_updated_date, due_date to timestamp | Raw layer is all text |
| 3 | Cast latitude, longitude to double | Raw layer is text |
| 4 | closed_date in the future -> null, flag is_invalid_closed_date | Source data error |
| 5 | closed_date before created_date -> flag, exclude from resolution time | Source data error |
| 6 | borough Unspecified -> Unknown | Consistent labels |
| 7 | Trim and upper-case borough, agency, complaint_type | Consistent grouping |
| 8 | Add resolution_days = closed_date - created_date (valid rows only) | Core KPI |
| 9 | Add is_closed, is_within_7_days, created_hour, created_dow, created_month | Dashboard and ML features |
| 10 | Rows with missing coordinates are kept, has_coordinates = false | Not needed for most KPIs |
| 11 | **Status is the source of truth for closure.** `is_closed = (status == 'Closed')`. A closed_date on a non-Closed request (1,512 rows, 2.7%, almost all DOB, DEP and DOT, median 0 days after creation) is treated as a first-action or response date, not a closure. Flag `status_conflict = true`, exclude from resolution-time and SLA KPIs, keep in volume KPIs. | Pattern concentrated in 3 agencies with near-zero gap, so closed_date is not a real closure date for these rows. |
**Dashboard caveat:** DOB, DEP and DOT resolution times are based only on requests with status Closed.