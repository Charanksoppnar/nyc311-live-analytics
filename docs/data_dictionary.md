# Data Dictionary

| Column | Type | Description | Notes |
|---|---|---|---|
| unique_key | text | Unique request ID | Primary key |
| created_date | timestamp | When request was created | |
| closed_date | timestamp | When request was closed | Null if open |
| agency | text | Responding agency code | |
| complaint_type | text | Main complaint category | |
| descriptor | text | Complaint detail | |
| borough | text | NYC borough | Has "Unspecified" values |
| incident_zip | text | ZIP code | Needs validation |
| status | text | Request status | |
| latitude / longitude | float | Location | Some missing |