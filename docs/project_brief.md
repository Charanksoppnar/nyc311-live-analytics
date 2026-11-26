# Project Brief: NYC 311 Live Analytics

## 1. Business context
NYC 311 is the city's non-emergency service line. Residents report issues
(noise, heating, potholes, etc.) and city agencies respond. Delays and
repeat complaints hurt residents and cost the city money.

## 2. Objective
Build a live analytics pipeline and dashboards that help city managers
see service performance and predict which requests will be slow.

## 3. Business questions
1. Which complaint types and boroughs generate the most requests, and how is that trending?
2. Which agencies close requests slowest?
3. How many requests are still open (backlog) and how old are they?
4. What factors drive long resolution time?
5. Can we predict at creation time whether a request will take more than 7 days?

## 4. KPIs
| KPI | Definition |
|---|---|
| Total requests | Count of unique_key in selected period |
| Avg resolution time (days) | avg(closed_date - created_date) for closed requests |
| SLA compliance % | Closed requests resolved within 7 days / all closed requests |
| Open backlog | Requests with status not Closed |
| Backlog age (days) | today - created_date for open requests |
| Month-over-month growth % | (this month - last month) / last month |

## 5. Data
- Source: NYC Open Data, 311 Service Requests (dataset id erm2-nwe9)
- Access: Socrata API, updated daily, real data, no synthetic data
- Load strategy: incremental, fetch only rows newer than the last loaded created_date
- Initial scope: last 12 months

## 6. Architecture
API -> Python ingest -> raw files -> PySpark clean -> PostgreSQL
-> SQL analysis -> Excel / Power BI / Tableau -> ML -> FastAPI -> React

## 7. Deliverables
Pipeline code, SQL scripts, Excel report, Power BI and Tableau dashboards,
ML model, React dashboard, daily automated refresh, README, LinkedIn post.

## 8. Assumptions and limits
- SLA of 7 days is our assumption (agencies have different real SLAs).
- Rows with closed_date before created_date are treated as errors.
- Open requests are excluded from resolution-time averages.