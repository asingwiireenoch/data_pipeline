-- AutoStream / pipeline results — example BigQuery (Standard SQL) queries
--
-- Project ID below matches backend GCP_PROJECT_ID / your service account.
-- If you use a different GCP project, run Find/Replace: radiant-rig-493414-m8 → your-project-id
--
-- Default dataset/table names match backend: BQ_DATASET, BQ_SUMMARY_TABLE, BQ_DETAIL_TABLE
--
-- Tables:
--   job_summary_metrics: job_id, metric_name, metric_value, unit
--   job_detail_rows:     job_id, dimension, bucket, record_count, avg_amount
--
-- Run in: BigQuery console → New query, or bq query --use_legacy_sql=false

-- -----------------------------------------------------------------------------
-- 1) Peek at raw rows (latest writes first if you add ingestion time; schema has no ts)
-- -----------------------------------------------------------------------------

SELECT *
FROM `radiant-rig-493414-m8.pipeline_results.job_summary_metrics`
ORDER BY job_id DESC
LIMIT 50;

SELECT *
FROM `radiant-rig-493414-m8.pipeline_results.job_detail_rows`
ORDER BY job_id DESC, record_count DESC
LIMIT 50;


-- -----------------------------------------------------------------------------
-- 2) One job: pivot summary metrics into columns (total_rows, distinct_groups)
-- -----------------------------------------------------------------------------

DECLARE target_job_id STRING DEFAULT 'paste-your-job-uuid-here';

SELECT
  job_id,
  MAX(IF(metric_name = 'total_rows', metric_value, NULL)) AS total_rows,
  MAX(IF(metric_name = 'distinct_groups', metric_value, NULL)) AS distinct_groups
FROM `radiant-rig-493414-m8.pipeline_results.job_summary_metrics`
WHERE job_id = target_job_id
GROUP BY job_id;


-- -----------------------------------------------------------------------------
-- 3) One job: detail breakdown (same data the UI table shows)
-- -----------------------------------------------------------------------------

DECLARE target_job_id STRING DEFAULT 'paste-your-job-uuid-here';

SELECT
  dimension,
  bucket,
  record_count,
  ROUND(avg_amount, 2) AS avg_amount
FROM `radiant-rig-493414-m8.pipeline_results.job_detail_rows`
WHERE job_id = target_job_id
ORDER BY record_count DESC;


-- -----------------------------------------------------------------------------
-- 4) Find jobs that processed the most rows (across all runs)
-- -----------------------------------------------------------------------------

SELECT
  job_id,
  MAX(IF(metric_name = 'total_rows', metric_value, NULL)) AS total_rows
FROM `radiant-rig-493414-m8.pipeline_results.job_summary_metrics`
GROUP BY job_id
ORDER BY total_rows DESC NULLS LAST
LIMIT 20;


-- -----------------------------------------------------------------------------
-- 5) Top “buckets” (e.g. car brands) by average price for a given job
-- -----------------------------------------------------------------------------

DECLARE target_job_id STRING DEFAULT 'paste-your-job-uuid-here';

SELECT
  bucket AS brand,
  record_count,
  ROUND(avg_amount, 2) AS avg_price
FROM `radiant-rig-493414-m8.pipeline_results.job_detail_rows`
WHERE job_id = target_job_id
ORDER BY avg_amount DESC NULLS LAST;


-- -----------------------------------------------------------------------------
-- 6) Compare two jobs side-by-side (same group column / different file runs)
-- -----------------------------------------------------------------------------

DECLARE job_a STRING DEFAULT 'first-job-uuid';
DECLARE job_b STRING DEFAULT 'second-job-uuid';

SELECT
  COALESCE(a.bucket, b.bucket) AS bucket,
  a.avg_amount AS avg_job_a,
  b.avg_amount AS avg_job_b,
  a.record_count AS n_a,
  b.record_count AS n_b
FROM `radiant-rig-493414-m8.pipeline_results.job_detail_rows` AS a
FULL OUTER JOIN `radiant-rig-493414-m8.pipeline_results.job_detail_rows` AS b
  ON a.bucket = b.bucket
 AND b.job_id = job_b
WHERE a.job_id = job_a
ORDER BY bucket;


-- -----------------------------------------------------------------------------
-- 7) Row counts loaded per job (summary + detail should be consistent for distinct_groups)
-- -----------------------------------------------------------------------------

SELECT
  s.job_id,
  MAX(IF(s.metric_name = 'distinct_groups', s.metric_value, NULL)) AS reported_groups,
  COUNT(DISTINCT d.bucket) AS detail_bucket_count,
  SUM(d.record_count) AS sum_of_group_counts
FROM `radiant-rig-493414-m8.pipeline_results.job_summary_metrics` AS s
LEFT JOIN `radiant-rig-493414-m8.pipeline_results.job_detail_rows` AS d
  ON d.job_id = s.job_id
GROUP BY s.job_id
ORDER BY s.job_id DESC
LIMIT 50;


-- -----------------------------------------------------------------------------
-- 8) Duplicate detection (load jobs append; re-runs with same job_id would duplicate)
-- -----------------------------------------------------------------------------

SELECT
  job_id,
  metric_name,
  COUNT(*) AS row_copies
FROM `radiant-rig-493414-m8.pipeline_results.job_summary_metrics`
GROUP BY job_id, metric_name
HAVING COUNT(*) > 1;


-- -----------------------------------------------------------------------------
-- 9) INFORMATION_SCHEMA: table size (bytes) — useful in billed projects
-- -----------------------------------------------------------------------------

SELECT
  table_name,
  total_logical_bytes,
  row_count
FROM `radiant-rig-493414-m8.pipeline_results.INFORMATION_SCHEMA.TABLE_STORAGE`
WHERE table_name IN ('job_summary_metrics', 'job_detail_rows');
