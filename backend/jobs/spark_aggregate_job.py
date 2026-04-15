#!/usr/bin/env python3
"""
PySpark batch job: S3 -> distributed map/shuffle/reduce -> local OSS result store.

Run by the API (subprocess) with environment variables set by spark_service.
Demonstrates MapReduce-style semantics via Spark's DAG execution engine.
"""
from __future__ import annotations

import os
import sys
import tempfile
import traceback
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlparse

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def _emit_stage(name: str) -> None:
    print(f"PIPELINE_STAGE {name}", flush=True)


def _emit_log(msg: str) -> None:
    print(f"PIPELINE_LOG {msg}", flush=True)


def _download_object_if_needed(s3_uri: str) -> str:
    if not (s3_uri.startswith("s3://") or s3_uri.startswith("s3a://")):
        return s3_uri

    parsed = urlparse(s3_uri.replace("s3a://", "s3://", 1))
    bucket = parsed.netloc
    key = parsed.path.lstrip("/")
    if not bucket or not key:
        raise RuntimeError(f"Invalid S3 URI: {s3_uri}")

    import boto3

    force_path = os.environ.get("S3_FORCE_PATH_STYLE", "").lower() in ("1", "true", "yes")
    endpoint = os.environ.get("S3_ENDPOINT_URL") or None
    client = boto3.client(
        "s3",
        aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID") or None,
        aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY") or None,
        region_name=os.environ.get("AWS_DEFAULT_REGION") or "us-east-1",
        endpoint_url=endpoint,
        config=boto3.session.Config(s3={"addressing_style": "path"}) if force_path else None,
    )
    suffix = Path(key).suffix or ".data"
    fd, local_path = tempfile.mkstemp(prefix="pipeline-input-", suffix=suffix)
    os.close(fd)
    _emit_log(f"Downloading {s3_uri} to local temp {local_path}")
    client.download_file(bucket, key, local_path)
    return local_path


def _to_float(value: object) -> float | None:
    if value is None:
        return None
    cleaned = re.sub(r"[^0-9.\-]", "", str(value).strip())
    if cleaned in ("", "-", ".", "-."):
        return None
    try:
        return float(cleaned)
    except Exception:
        return None


def _run_python_aggregate(
    input_uri: str,
    job_type: str,
    group_col: str,
    value_col: str,
) -> tuple[list[dict], int, str]:
    path = Path(input_uri)
    ext = path.suffix.lower()
    records: list[dict] = []
    if ext == ".json":
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                records.append(json.loads(line))
    elif ext in (".csv", ".txt", ""):
        with path.open("r", encoding="utf-8", newline="") as f:
            records = list(csv.DictReader(f))
    else:
        raise RuntimeError(
            f"Unsupported file extension '{ext}' without PySpark. Use CSV/JSON or install pyspark."
        )

    if not records:
        return [], 0, group_col

    columns = list(records[0].keys())
    if group_col not in records[0]:
        fallback_group = None
        for c in columns:
            sample = next((r.get(c) for r in records if r.get(c) not in (None, "")), None)
            if _to_float(sample) is None:
                fallback_group = c
                break
        group_col = fallback_group or columns[0]
        _emit_log(f"GROUP_COL not found; using '{group_col}'")

    if value_col not in records[0]:
        for c in columns:
            if c == group_col:
                continue
            sample = next((r.get(c) for r in records if r.get(c) not in (None, "")), None)
            if _to_float(sample) is not None:
                value_col = c
                _emit_log(f"VALUE_COL not found; using '{value_col}'")
                break

    buckets: dict[str, dict[str, float | int]] = {}
    total_rows = 0
    for rec in records:
        if job_type == "filter" and not rec.get(group_col):
            continue
        key = str(rec.get(group_col, "null"))
        if not key:
            key = "null"
        total_rows += 1
        cur = buckets.setdefault(key, {"count": 0, "sum": 0.0, "has_value": 0})
        cur["count"] = int(cur["count"]) + 1
        if job_type != "wordcount":
            raw = rec.get(value_col)
            parsed = _to_float(raw)
            if parsed is not None:
                cur["sum"] = float(cur["sum"]) + parsed
                cur["has_value"] = int(cur["has_value"]) + 1

    detail_payload: list[dict] = []
    for bucket, stats in sorted(buckets.items(), key=lambda kv: int(kv[1]["count"]), reverse=True):
        has_val = int(stats["has_value"])
        avg = (float(stats["sum"]) / has_val) if has_val > 0 else None
        detail_payload.append(
            {
                "dimension": str(group_col),
                "bucket": bucket,
                "record_count": int(stats["count"]),
                "avg_amount": avg,
            }
        )
    return detail_payload, total_rows, group_col


def main() -> int:
    required = ["JOB_ID", "S3_URI", "JOB_TYPE"]
    for k in required:
        if not os.environ.get(k):
            print(f"Missing env var: {k}", file=sys.stderr)
            return 1

    job_id = os.environ["JOB_ID"]
    s3_uri = os.environ["S3_URI"]
    job_type = os.environ.get("JOB_TYPE", "aggregate")
    group_col = os.environ.get("GROUP_COL", "VendorID")
    value_col = os.environ.get("VALUE_COL", "fare_amount")

    spark_available = True
    try:
        from pyspark.sql import SparkSession, functions as F
    except ImportError:
        spark_available = False
        _emit_log("PySpark not available; using local Python fallback processor")

    _emit_stage("ingestion")
    local_file = (os.environ.get("PIPELINE_LOCAL_FILE") or "").strip()
    if local_file and Path(local_file).is_file():
        input_uri = str(Path(local_file).resolve())
        _emit_log(f"Using local file path from PIPELINE_LOCAL_FILE: {input_uri}")
    else:
        input_uri = _download_object_if_needed(s3_uri)
    use_submit_master = os.environ.get("SPARK_USE_SUBMIT_MASTER", "").lower() in ("1", "true", "yes")

    spark = None
    if spark_available:
        builder = SparkSession.builder.appName("AutoStream")
        if not use_submit_master:
            builder = builder.master(os.environ.get("SPARK_MASTER", "local[*]"))
        spark = (
            builder.config("spark.sql.shuffle.partitions", os.environ.get("SPARK_SHUFFLE_PARTITIONS", "8"))
            .getOrCreate()
        )

    try:
        path_lower = input_uri.lower()
        _emit_log(f"Reading {input_uri}")
        if not spark_available:
            _emit_stage("map_transform")
            _emit_stage("shuffle_reduce")
            detail_payload, total_rows, group_col = _run_python_aggregate(
                input_uri, job_type, group_col, value_col
            )
        else:
            if path_lower.endswith(".parquet") or path_lower.endswith(".parquet/"):
                df = spark.read.parquet(input_uri)
            elif path_lower.endswith(".json") or path_lower.endswith(".json.gz"):
                df = spark.read.json(input_uri)
            else:
                df = (
                    spark.read.option("header", "true")
                    .option("inferSchema", "true")
                    .option("multiLine", "false")
                    .csv(input_uri)
                )

            _emit_stage("map_transform")
            if job_type == "filter":
                if group_col in df.columns:
                    df = df.filter(F.col(group_col).isNotNull())
            elif job_type == "wordcount":
                # Tabular word-count analogue: count distinct string tokens in the chosen column.
                resolved = group_col if group_col in df.columns else (df.columns[0] if df.columns else None)
                if not resolved:
                    raise RuntimeError("No columns available for wordcount")
                df = df.select(F.col(resolved).cast("string").alias("token")).filter(F.col("token").isNotNull())
                group_col = "token"

            if group_col not in df.columns:
                dtype_map = dict(df.dtypes)
                non_numeric = [
                    c for c, t in dtype_map.items()
                    if not any(k in t for k in ("int", "bigint", "double", "float", "decimal"))
                ]
                group_col = non_numeric[0] if non_numeric else df.columns[0]
                _emit_log(f"GROUP_COL not found; using '{group_col}'")

            resolved_value_col = value_col
            if resolved_value_col not in df.columns:
                dtype_map = dict(df.dtypes)
                numeric_cols = [
                    c for c, t in dtype_map.items()
                    if c != group_col and any(k in t for k in ("int", "bigint", "double", "float", "decimal"))
                ]
                if numeric_cols:
                    resolved_value_col = numeric_cols[0]
                    _emit_log(f"VALUE_COL not found; using '{resolved_value_col}'")

            has_value = resolved_value_col in df.columns and job_type != "wordcount"
            _emit_stage("shuffle_reduce")
            if has_value:
                numeric_value = F.regexp_replace(
                    F.col(resolved_value_col).cast("string"),
                    r"[^0-9.\-]",
                    "",
                ).cast("double")
                agg = df.groupBy(group_col).agg(
                    F.count(F.lit(1)).alias("record_count"),
                    F.avg(numeric_value).alias("avg_amount"),
                )
            else:
                agg = df.groupBy(group_col).agg(
                    F.count(F.lit(1)).alias("record_count"),
                    F.lit(None).cast("double").alias("avg_amount"),
                )

            # Materialize aggregates at the driver for warehouse load (exam datasets: bounded groups).
            rows = agg.collect()
            total_rows = df.count()
            detail_payload = []
            for r in rows:
                bucket_val = r[group_col]
                detail_payload.append(
                    {
                        "dimension": str(group_col),
                        "bucket": str(bucket_val) if bucket_val is not None else "null",
                        "record_count": int(r["record_count"]),
                        "avg_amount": float(r["avg_amount"]) if r["avg_amount"] is not None else None,
                    }
                )

        _emit_stage("aggregation")
        if not spark_available:
            # Python fallback already produced detail rows.
            pass

        _emit_stage("write_results")
        from services import bigquery_service

        summary_rows = [
            {
                "job_id": job_id,
                "metric_name": "total_rows",
                "metric_value": float(total_rows),
                "unit": "count",
            },
            {
                "job_id": job_id,
                "metric_name": "distinct_groups",
                "metric_value": float(len(detail_payload)),
                "unit": "count",
            },
        ]

        for r in detail_payload:
            r["job_id"] = job_id

        bigquery_service.store_job_results(summary_rows, detail_payload)

        _emit_stage("completed")
        _emit_log(
            "BigQuery warehouse write successful"
            if bigquery_service._use_bigquery()
            else "Local SQLite results store write successful"
        )
        return 0
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        try:
            spark.stop()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
