"""
Application configuration loaded from environment variables.
Never commit real secrets — use .env locally and secret managers in production.
"""
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

# Always resolve .env next to this package so AWS/DB settings load even when
# uvicorn is started from the repo root (cwd would otherwise miss backend/.env).
_BACKEND_DIR = Path(__file__).resolve().parent
_BACKEND_ENV = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_ENV) if _BACKEND_ENV.is_file() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AutoStream API"
    debug: bool = False
    secret_key: str = "change-me-in-production-use-openssl-rand-hex-32"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # SQLite by default; set DATABASE_URL for Postgres on Railway/Render
    database_url: str = "sqlite+aiosqlite:///./pipeline.db"

    # S3-compatible object storage (AWS S3 / MinIO)
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"
    s3_endpoint_url: Optional[str] = None
    s3_force_path_style: bool = False
    s3_bucket_name: str = ""
    s3_raw_prefix: str = "raw/"

    # GCP BigQuery
    gcp_project_id: str = ""
    bq_dataset: str = "pipeline_results"
    bq_summary_table: str = "job_summary_metrics"
    bq_detail_table: str = "job_detail_rows"
    google_application_credentials: Optional[str] = None
    # Warehouse for pipeline aggregates: bigquery (default) or sqlite (offline/dev only).
    results_backend: str = "bigquery"
    results_sqlite_path: str = ".dist/results/results.db"

    # Spark / pipeline runner
    # subprocess: run PySpark locally via PIPELINE_PYTHON_EXECUTABLE
    # emr: add_job_flow_steps(spark-submit) on EMR_CLUSTER_ID
    spark_backend: str = "subprocess"
    spark_submitter: str = "python"  # python | spark-submit
    spark_job_script: str = "jobs/spark_aggregate_job.py"
    pipeline_python_executable: str = "python"
    spark_master: str = "local[*]"
    # EMR (when spark_backend=emr)
    emr_cluster_id: Optional[str] = None
    emr_spark_script_s3_uri: Optional[str] = None  # e.g. s3://my-bucket/scripts/spark_aggregate_job.py
    emr_step_poll_seconds: int = 15
    emr_step_timeout_seconds: int = 7200
    # Path on EMR master node to service account JSON (provision via bootstrap or S3 cp)
    emr_gcp_credentials_local_path: str = "/home/hadoop/gcp-sa.json"
    # If True, Spark uses EC2 instance profile for S3A on EMR (recommended)
    emr_s3_use_instance_profile: bool = True

    # Rate limits (SlowAPI)
    rate_limit_upload: str = "10/minute"
    rate_limit_pipeline: str = "5/minute"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
