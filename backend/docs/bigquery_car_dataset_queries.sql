-- =============================================================================
-- BigQuery queries for car datasets (AutoStream)
--
-- Project: radiant-rig-493414-m8 (replace if your GCP project differs)
--
-- TWO KINDS OF QUERIES:
--   A) Pipeline warehouse ONLY — uses dataset `pipeline_results` (created by AutoStream).
--       Run these if you have NOT uploaded raw CSVs. No `car_raw` needed.
--   B) OPTIONAL raw-file analytics — dataset `car_raw` does NOT exist until YOU create it.
--       Error "Dataset ... car_raw was not found" means you skipped setup below.
--
-- SETUP FOR SECTION B (run once in BigQuery, then upload CSVs / JSON):
--   1) Create empty dataset (same region US as pipeline_results):
--
--      CREATE SCHEMA IF NOT EXISTS `radiant-rig-493414-m8.car_raw`
--      OPTIONS (location = 'US');
--
--   2) In BigQuery UI: Add data → Upload → pick each file from `.dist/car-datasets/`
--      and create tables with these names (must match queries in section B):
--        used_listings      ← cars_used_listings.csv
--        service_records    ← cars_service_records.csv
--        ev_charging        ← cars_ev_charging.csv
--        mixed_prices       ← cars_mixed_price_formats.csv
--        sales_events       ← cars_sales_events.json  (format: JSONL / newline-delimited JSON)
--
--   If you skip step 1–2, use SECTION A only (`pipeline_results.*`).
-- =============================================================================

-- -----------------------------------------------------------------------------
-- A) PIPELINE RESULTS (always populated after a successful job)
--    Tables: pipeline_results.job_summary_metrics, pipeline_results.job_detail_rows
--    Columns: job_id, dimension (e.g. "brand"), bucket (group value), record_count, avg_amount
-- -----------------------------------------------------------------------------

-- A1) Latest jobs: how many rows and groups each run processed
SELECT
  job_id,
  MAX(IF(metric_name = 'total_rows', metric_value, NULL)) AS input_rows,
  MAX(IF(metric_name = 'distinct_groups', metric_value, NULL)) AS num_groups
FROM `radiant-rig-493414-m8.pipeline_results.job_summary_metrics`
GROUP BY job_id
ORDER BY job_id DESC
LIMIT 20;


-- A2) One job: brand (or any group column) averages — use your job UUID from the UI
DECLARE job STRING DEFAULT 'paste-job-id-from-pipeline-ui';

SELECT
  bucket AS group_value,
  record_count,
  ROUND(avg_amount, 2) AS avg_metric
FROM `radiant-rig-493414-m8.pipeline_results.job_detail_rows`
WHERE job_id = job
  AND dimension = 'brand'   -- change to 'fuel_type', 'city', etc. if that was group_col
ORDER BY record_count DESC;


-- A3) Compare two pipeline runs (e.g. same file, different group_col)
DECLARE job_a STRING DEFAULT 'first-job-uuid';
DECLARE job_b STRING DEFAULT 'second-job-uuid';

SELECT
  COALESCE(a.bucket, b.bucket) AS bucket,
  a.record_count AS n_a,
  ROUND(a.avg_amount, 2) AS avg_a,
  b.record_count AS n_b,
  ROUND(b.avg_amount, 2) AS avg_b
FROM `radiant-rig-493414-m8.pipeline_results.job_detail_rows` a
FULL OUTER JOIN `radiant-rig-493414-m8.pipeline_results.job_detail_rows` b
  ON a.bucket = b.bucket AND b.job_id = job_b
WHERE a.job_id = job_a
ORDER BY bucket;


-- -----------------------------------------------------------------------------
-- B) RAW DATA — requires dataset `car_raw` + uploaded tables (see SETUP above).
--    If you see "Dataset ... car_raw was not found", run Section A only, or create `car_raw`.
-- -----------------------------------------------------------------------------

-- B1) Used listings — average price by brand
SELECT
  brand,
  COUNT(*) AS listings,
  ROUND(AVG(price_usd), 2) AS avg_price_usd,
  ROUND(AVG(mileage_km), 0) AS avg_mileage_km
FROM `radiant-rig-493414-m8.car_raw.used_listings`
GROUP BY brand
ORDER BY avg_price_usd DESC;


-- B2) Used listings — average price by fuel type
SELECT
  fuel_type,
  COUNT(*) AS n,
  ROUND(AVG(price_usd), 2) AS avg_price_usd
FROM `radiant-rig-493414-m8.car_raw.used_listings`
GROUP BY fuel_type
ORDER BY n DESC;


-- B3) Used listings — model years with strongest demand (count) and median price
SELECT
  year,
  COUNT(*) AS listings,
  APPROX_QUANTILES(price_usd, 100)[OFFSET(50)] AS median_price_usd
FROM `radiant-rig-493414-m8.car_raw.used_listings`
GROUP BY year
ORDER BY year DESC;


-- B4) Service records — average cost by service type
SELECT
  service_type,
  COUNT(*) AS jobs,
  ROUND(AVG(service_cost_usd), 2) AS avg_cost_usd,
  ROUND(AVG(vehicle_age_years), 1) AS avg_vehicle_age
FROM `radiant-rig-493414-m8.car_raw.service_records`
GROUP BY service_type
ORDER BY avg_cost_usd DESC;


-- B5) Service records — total spend by workshop region
SELECT
  workshop_region,
  COUNT(*) AS services,
  ROUND(SUM(service_cost_usd), 2) AS total_spend_usd
FROM `radiant-rig-493414-m8.car_raw.service_records`
GROUP BY workshop_region
ORDER BY total_spend_usd DESC;


-- B6) EV charging — energy and cost by city
SELECT
  city,
  COUNT(*) AS sessions,
  ROUND(SUM(energy_kwh), 2) AS total_kwh,
  ROUND(AVG(cost_usd), 2) AS avg_session_cost_usd
FROM `radiant-rig-493414-m8.car_raw.ev_charging`
GROUP BY city
ORDER BY total_kwh DESC;


-- B7) EV charging — DC Fast vs AC: average energy per session
SELECT
  charger_type,
  COUNT(*) AS sessions,
  ROUND(AVG(energy_kwh), 2) AS avg_kwh,
  ROUND(AVG(cost_usd), 2) AS avg_cost_usd
FROM `radiant-rig-493414-m8.car_raw.ev_charging`
GROUP BY charger_type;


-- B8) Mixed price formats — parse messy price strings to numbers (matches pipeline cleaning idea)
SELECT
  brand,
  country,
  SAFE_CAST(REGEXP_REPLACE(price, r'[^0-9.]', '') AS FLOAT64) AS price_numeric
FROM `radiant-rig-493414-m8.car_raw.mixed_prices`
WHERE SAFE_CAST(REGEXP_REPLACE(price, r'[^0-9.]', '') AS FLOAT64) IS NOT NULL
LIMIT 20;


-- B9) Mixed prices — average parsed price by brand
SELECT
  brand,
  COUNT(*) AS n,
  ROUND(AVG(SAFE_CAST(REGEXP_REPLACE(price, r'[^0-9.]', '') AS FLOAT64)), 2) AS avg_price_parsed
FROM `radiant-rig-493414-m8.car_raw.mixed_prices`
GROUP BY brand
HAVING n > 0
ORDER BY avg_price_parsed DESC;


-- B10) Sales events (JSON lines) — revenue and discounts by dealer city
SELECT
  dealer_city,
  COUNT(*) AS events,
  ROUND(SUM(sold_price_usd), 2) AS total_sold_usd,
  ROUND(AVG(discount_usd), 2) AS avg_discount_usd
FROM `radiant-rig-493414-m8.car_raw.sales_events`
GROUP BY dealer_city
ORDER BY total_sold_usd DESC;


-- B11) Sales events — brand leaderboard by units sold
SELECT
  brand,
  COUNT(*) AS units,
  ROUND(AVG(sold_price_usd), 2) AS avg_sale_usd
FROM `radiant-rig-493414-m8.car_raw.sales_events`
GROUP BY brand
ORDER BY units DESC;
