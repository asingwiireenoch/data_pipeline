"""Result store service with BigQuery (warehouse) and SQLite fallback."""
from __future__ import annotations

import csv
import io
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple

from config import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)
_settings = get_settings()
_bq_client = None


def _db_path() -> Path:
    p = Path(_settings.results_sqlite_path).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _use_bigquery() -> bool:
    return (_settings.results_backend or "sqlite").lower() == "bigquery"


def _get_bq_client():
    global _bq_client
    if _bq_client is not None:
        return _bq_client
    from google.cloud import bigquery
    from google.oauth2 import service_account

    if _settings.google_application_credentials:
        creds = service_account.Credentials.from_service_account_file(
            _settings.google_application_credentials
        )
        _bq_client = bigquery.Client(
            project=_settings.gcp_project_id or creds.project_id,
            credentials=creds,
        )
    else:
        _bq_client = bigquery.Client(project=_settings.gcp_project_id or None)
    return _bq_client


def ensure_dataset_and_tables() -> None:
    if _use_bigquery():
        from google.cloud import bigquery

        client = _get_bq_client()
        ds_id = _settings.bq_dataset
        ds_ref = bigquery.Dataset(f"{client.project}.{ds_id}")
        ds_ref.location = "US"
        client.create_dataset(ds_ref, exists_ok=True)

        summary = bigquery.Table(f"{client.project}.{ds_id}.{_settings.bq_summary_table}")
        summary.schema = [
            bigquery.SchemaField("job_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("metric_name", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("metric_value", "FLOAT64", mode="REQUIRED"),
            bigquery.SchemaField("unit", "STRING", mode="NULLABLE"),
        ]
        client.create_table(summary, exists_ok=True)

        detail = bigquery.Table(f"{client.project}.{ds_id}.{_settings.bq_detail_table}")
        detail.schema = [
            bigquery.SchemaField("job_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("dimension", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("bucket", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("record_count", "INT64", mode="REQUIRED"),
            bigquery.SchemaField("avg_amount", "FLOAT64", mode="NULLABLE"),
        ]
        client.create_table(detail, exists_ok=True)
        logger.info("BigQuery dataset/tables verified in project %s", client.project)
        return

    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS summary_metrics (
              job_id TEXT NOT NULL,
              metric_name TEXT NOT NULL,
              metric_value REAL NOT NULL,
              unit TEXT,
              PRIMARY KEY (job_id, metric_name)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS detail_rows (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              job_id TEXT NOT NULL,
              dimension TEXT NOT NULL,
              bucket TEXT NOT NULL,
              record_count INTEGER NOT NULL,
              avg_amount REAL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_detail_job_count ON detail_rows(job_id, record_count DESC)"
        )
    logger.info("SQLite result tables verified at %s", _db_path())


def store_job_results(summary_rows: List[dict], detail_rows: List[dict]) -> None:
    ensure_dataset_and_tables()
    if not summary_rows:
        raise ValueError("summary_rows cannot be empty")
    job_id = str(summary_rows[0]["job_id"])

    if _use_bigquery():
        from google.cloud import bigquery

        client = _get_bq_client()
        summary_table = f"{client.project}.{_settings.bq_dataset}.{_settings.bq_summary_table}"
        detail_table = f"{client.project}.{_settings.bq_dataset}.{_settings.bq_detail_table}"

        # Free-tier compatible write path: load jobs (not DML, not streaming insert).
        # job_id is unique per pipeline run, so append semantics are safe.
        load_cfg = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        )
        client.load_table_from_json(summary_rows, summary_table, job_config=load_cfg).result()
        if detail_rows:
            client.load_table_from_json(detail_rows, detail_table, job_config=load_cfg).result()
        return

    with _connect() as conn:
        conn.execute("DELETE FROM summary_metrics WHERE job_id = ?", (job_id,))
        conn.execute("DELETE FROM detail_rows WHERE job_id = ?", (job_id,))
        conn.executemany(
            """
            INSERT INTO summary_metrics(job_id, metric_name, metric_value, unit)
            VALUES(?, ?, ?, ?)
            """,
            [
                (
                    str(r["job_id"]),
                    str(r["metric_name"]),
                    float(r["metric_value"]),
                    r.get("unit"),
                )
                for r in summary_rows
            ],
        )
        if detail_rows:
            conn.executemany(
                """
                INSERT INTO detail_rows(job_id, dimension, bucket, record_count, avg_amount)
                VALUES(?, ?, ?, ?, ?)
                """,
                [
                    (
                        str(r["job_id"]),
                        str(r["dimension"]),
                        str(r["bucket"]),
                        int(r["record_count"]),
                        float(r["avg_amount"]) if r.get("avg_amount") is not None else None,
                    )
                    for r in detail_rows
                ],
            )


def _bq_query_params(job_id: str, extra: list[tuple[str, str, Any]] | None = None):
    from google.cloud import bigquery

    params = [bigquery.ScalarQueryParameter("jid", "STRING", job_id)]
    if extra:
        params.extend(bigquery.ScalarQueryParameter(n, t, v) for n, t, v in extra)
    return bigquery.QueryJobConfig(query_parameters=params)


def bq_ping() -> dict:
    try:
        if _use_bigquery():
            client = _get_bq_client()
            list(client.query("SELECT 1 AS ok").result())
            return {"ok": True, "backend": "bigquery", "project": client.project}
        with _connect() as conn:
            conn.execute("SELECT 1")
        return {"ok": True, "backend": "sqlite", "path": str(_db_path())}
    except Exception as e:
        logger.warning("Results store ping failed: %s", e)
        return {"ok": False, "error": str(e)}


def fetch_summary(job_id: str) -> Tuple[List[dict], Dict[str, List[dict]]]:
    if _use_bigquery():
        client = _get_bq_client()
        summary_table = f"`{client.project}.{_settings.bq_dataset}.{_settings.bq_summary_table}`"
        detail_table = f"`{client.project}.{_settings.bq_dataset}.{_settings.bq_detail_table}`"
        rows = list(
            client.query(
                f"SELECT metric_name, metric_value, unit FROM {summary_table} WHERE job_id = @jid ORDER BY metric_name",
                job_config=_bq_query_params(job_id),
            ).result()
        )
        detail_rows = [
            dict(r.items())
            for r in client.query(
                f"""
                SELECT dimension, bucket, record_count, avg_amount
                FROM {detail_table}
                WHERE job_id = @jid
                ORDER BY record_count DESC
                LIMIT 50
                """,
                job_config=_bq_query_params(job_id),
            ).result()
        ]
        metrics = [
            {"name": r.metric_name, "value": float(r.metric_value), "unit": r.unit}
            for r in rows
        ]
        chart_series = {
            "by_dimension": [
                {"name": r["bucket"], "count": r["record_count"], "avg": r.get("avg_amount")}
                for r in detail_rows
            ]
        }
        return metrics, chart_series

    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT metric_name, metric_value, unit
            FROM summary_metrics
            WHERE job_id = ?
            ORDER BY metric_name
            """,
            (job_id,),
        ).fetchall()
        detail_rows = conn.execute(
            """
            SELECT dimension, bucket, record_count, avg_amount
            FROM detail_rows
            WHERE job_id = ?
            ORDER BY record_count DESC
            LIMIT 50
            """,
            (job_id,),
        ).fetchall()

    metrics = [
        {"name": r["metric_name"], "value": float(r["metric_value"]), "unit": r["unit"]}
        for r in rows
    ]
    chart_series = {
        "by_dimension": [
            {"name": r["bucket"], "count": r["record_count"], "avg": r["avg_amount"]}
            for r in detail_rows
        ]
    }
    return metrics, chart_series


def fetch_table_page(job_id: str, page: int, page_size: int) -> Tuple[List[str], List[Dict[str, Any]], int]:
    offset = (page - 1) * page_size
    if _use_bigquery():
        client = _get_bq_client()
        detail_table = f"`{client.project}.{_settings.bq_dataset}.{_settings.bq_detail_table}`"
        total = int(
            list(
                client.query(
                    f"SELECT COUNT(1) AS c FROM {detail_table} WHERE job_id = @jid",
                    job_config=_bq_query_params(job_id),
                ).result()
            )[0].c
        )
        rows = [
            dict(r.items())
            for r in client.query(
                f"""
                SELECT dimension, bucket, record_count, avg_amount
                FROM {detail_table}
                WHERE job_id = @jid
                ORDER BY record_count DESC
                LIMIT @lim OFFSET @off
                """,
                job_config=_bq_query_params(
                    job_id,
                    [("lim", "INT64", page_size), ("off", "INT64", offset)],
                ),
            ).result()
        ]
        columns = ["dimension", "bucket", "record_count", "avg_amount"]
        return columns, rows, total

    with _connect() as conn:
        total = int(
            conn.execute(
                "SELECT COUNT(1) AS c FROM detail_rows WHERE job_id = ?",
                (job_id,),
            ).fetchone()["c"]
        )
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT dimension, bucket, record_count, avg_amount
                FROM detail_rows
                WHERE job_id = ?
                ORDER BY record_count DESC
                LIMIT ? OFFSET ?
                """,
                (job_id, page_size, offset),
            ).fetchall()
        ]
    columns = ["dimension", "bucket", "record_count", "avg_amount"]
    return columns, rows, total


def export_job_csv(job_id: str) -> str:
    if _use_bigquery():
        client = _get_bq_client()
        detail_table = f"`{client.project}.{_settings.bq_dataset}.{_settings.bq_detail_table}`"
        rows = list(
            client.query(
                f"""
                SELECT dimension, bucket, record_count, avg_amount
                FROM {detail_table}
                WHERE job_id = @jid
                ORDER BY record_count DESC
                """,
                job_config=_bq_query_params(job_id),
            ).result()
        )
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["dimension", "bucket", "record_count", "avg_amount"])
        for r in rows:
            w.writerow([r.dimension, r.bucket, r.record_count, r.avg_amount])
        return buf.getvalue()

    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT dimension, bucket, record_count, avg_amount
            FROM detail_rows
            WHERE job_id = ?
            ORDER BY record_count DESC
            """,
            (job_id,),
        ).fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["dimension", "bucket", "record_count", "avg_amount"])
    for r in rows:
        w.writerow([r["dimension"], r["bucket"], r["record_count"], r["avg_amount"]])
    return buf.getvalue()


def approximate_bytes_used() -> int:
    """Approximate bytes used by configured result store."""
    try:
        if _use_bigquery():
            client = _get_bq_client()
            sql = f"""
                SELECT SUM(total_logical_bytes) AS s
                FROM `{client.project}.{_settings.bq_dataset}.INFORMATION_SCHEMA.TABLE_STORAGE`
            """
            row = list(client.query(sql).result())[0]
            return int(row.s or 0)
        return int(_db_path().stat().st_size) if _db_path().exists() else 0
    except Exception:
        return 0
