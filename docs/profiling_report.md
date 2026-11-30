# Raw Data Profiling Report

Generated: 2026-11-30 13:13

- Rows loaded across all runs: **85,620**
- Unique requests (after keeping latest version): **56,327**
- Duplicate rows across runs: **29,293**
- Columns: **44**
- created_date range: 2021-06-14 10:42:50 to 2026-11-28 02:06:21

## Data quality checks
| check | rows | pct | 
 | ---|---|---|
 |created_date missing or unparseable|0|0.0 | 
 |created_date in the future|0|0.0 | 
 |closed_date in future|2|0.0 | 
 |closed_date before created_date|37|0.07 | 
 | status Closed but closed_date missing|0|0.0 | 
 |closed_date present but status not Closed|1512|2.68 | 
 |borough is Unspecified|59|0.1 | 
 |incident_zip not 5 digits|0|0.0 | 
 |coordinates missing|789|1.4 | 
 |coordinates outside NYC|0|0.0 | 

## Null % and distinct values per column
| column | null_pct | distinct | 
 | ---|---|---|
 |taxi_company_borough|99.9|5 | 
 |due_date|99.8|79 | 
 |road_ramp|99.7|21 | 
 |bridge_highway_direction|99.7|58 | 
 |bridge_highway_segment|99.5|97 | 
 |bridge_highway_name|99.5|51 | 
 |taxi_pick_up_location|99.1|390 | 
 |vehicle_type|96.2|8 | 
 |facility_type|96.1|2 | 
 |landmark|47.1|3715 | 
 |descriptor_2|41.9|440 | 
 |cross_street_2|41.8|4237 | 
 |cross_street_1|41.8|4234 | 
 |intersection_street_1|40.4|3997 | 
 |intersection_street_2|40.3|4047 | 
 |closed_date|35.5|19944 | 
 |resolution_description|10.0|323 | 
 |resolution_action_updated_date|9.9|21338 | 
 |bbl|9.8|24535 | 
 |location_type|7.2|100 | 
 |city|4.8|52 | 
 |incident_address|3.6|28528 | 
 |street_name|3.6|4873 | 
 |council_district|1.9|51 | 
 |x_coordinate_state_plane|1.4|23778 | 
 |y_coordinate_state_plane|1.4|25702 | 
 |latitude|1.4|29343 | 
 |location|1.4|29343 | 
 |longitude|1.4|29343 | 
 |incident_zip|1.0|211 | 
 |address_type|0.6|5 | 
 |agency_name|0.0|14 | 
 |created_date|0.0|46438 | 
 |unique_key|0.0|56327 | 
 |descriptor|0.0|602 | 
 |agency|0.0|14 | 
 |complaint_type|0.0|151 | 
 |borough|0.0|6 | 
 |park_facility_name|0.0|2 | 
 |open_data_channel_type|0.0|4 | 
 |community_board|0.0|76 | 
 |status|0.0|5 | 
 |police_precinct|0.0|78 | 
 |park_borough|0.0|6 | 

## Resolution time in days (valid closed requests)
| index | resolution_days | 
 | ---|---|
 |count|36312.0 | 
 |mean|1.85 | 
 |std|16.14 | 
 |min|0.0 | 
 |25%|0.03 | 
 |50%|0.12 | 
 |75%|0.82 | 
 |max|1992.3 | 

Share of closed requests taking more than 7 days: **3.9%**

## Status
| status | rows | pct | 
 | ---|---|---|
 |Closed|34839|61.9 | 
 |Open|14667|26.0 | 
 |In Progress|6647|11.8 | 
 |Assigned|161|0.3 | 
 |Pending|13|0.0 | 

## Borough
| borough | rows | pct | 
 | ---|---|---|
 |BROOKLYN|17507|31.1 | 
 |QUEENS|12922|22.9 | 
 |BRONX|12550|22.3 | 
 |MANHATTAN|11340|20.1 | 
 |STATEN ISLAND|1949|3.5 | 
 |Unspecified|59|0.1 | 

## Top agencies
| agency | rows | pct | 
 | ---|---|---|
 |NYPD|20670|36.7 | 
 |HPD|19702|35.0 | 
 |DOT|3661|6.5 | 
 |DSNY|3135|5.6 | 
 |DEP|2706|4.8 | 
 |DPR|1789|3.2 | 
 |DOB|1523|2.7 | 
 |DHS|1111|2.0 | 
 |DOHMH|1109|2.0 | 
 |TLC|522|0.9 | 

## Top complaint types
| complaint_type | rows | pct | 
 | ---|---|---|
 |HEAT/HOT WATER|9860|17.5 | 
 |Illegal Parking|8564|15.2 | 
 |Noise - Residential|5092|9.0 | 
 |Blocked Driveway|2864|5.1 | 
 |UNSANITARY CONDITION|2136|3.8 | 
 |PLUMBING|1435|2.5 | 
 |WATER LEAK|1196|2.1 | 
 |Traffic Signal Condition|1185|2.1 | 
 |PAINT/PLASTER|1136|2.0 | 
 |Noise|1014|1.8 | 
 |DOOR/WINDOW|980|1.7 | 
 |Noise - Street/Sidewalk|972|1.7 | 
 |Damaged Tree|921|1.6 | 
 |GENERAL|864|1.5 | 
 |Abandoned Vehicle|851|1.5 | 

## Channel
| open_data_channel_type | rows | pct | 
 | ---|---|---|
 |ONLINE|30692|54.5 | 
 |PHONE|11898|21.1 | 
 |MOBILE|9568|17.0 | 
 |UNKNOWN|4169|7.4 | 