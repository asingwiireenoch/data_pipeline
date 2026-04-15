"""
Launch PySpark batch jobs: local subprocess OR AWS EMR (spark-submit step).

Spark performs map/shuffle/reduce internally; this module orchestrates execution
and maps coarse status to the pipeline_jobs table.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Optional

from sqlalchemy import select

from config import get_settings
from database import async_session_factory
from db.models import JobStatus, PipelineJob
from services import emr_service, s3_service
from utils.logger import get_logger

logger = get_logger(__name__)
_settings = get_settings()

_running: dict[str, asyncio.subprocess.Process] = {}
_emr_steps: dict[str, tuple[str, str]] = {}


def _job_script_path() -> Path:
    backend_root = Path(__file__).resolve().parent.parent
    return (backend_root / _settings.spark_job_script).resolve()


async def _update_job(
    public_id: str,
    *,
    status: Optional[str] = None,
    stage: Optional[str] = None,
    error: Optional[str] = None,
    stages_dict: Optional[dict] = None,
) -> None:
    async with async_session_factory() as session:
        result = await session.execute(select(PipelineJob).where(PipelineJob.public_id == public_id))
        job = result.scalar_one_or_none()
        if not job:
            return
        if status is not None:
            job.status = status
        if stage is not None:
            job.current_stage = stage
        if error is not None:
            job.error_message = error
        if stages_dict is not None:
            job.stages = stages_dict
        await session.commit()


async def _pump_stdout(
    stream: asyncio.StreamReader,
    public_id: str,
) -> list[str]:
    tail: list[str] = []
    while True:
        line = await stream.readline()
        if not line:
            break
        text = line.decode(errors="replace").strip()
        if not text:
            continue
        if text.startswith("PIPELINE_STAGE "):
            stage = text.split(" ", 1)[1].strip()
            await _update_job(public_id, stage=stage)
            logger.info("[%s] stage=%s", public_id, stage)
        elif text.startswith("PIPELINE_LOG "):
            msg = text[13:]
            logger.info("[%s] %s", public_id, msg)
            tail.append(msg)
        else:
            logger.warning("[%s] %s", public_id, text)
            tail.append(text)
        if len(tail) > 20:
            tail = tail[-20:]
    return tail


def _pipeline_env(
    public_id: str,
    s3_input_full_key: str,
    job_type: str,
    group_col: str,
    value_col: str,
    *,
    for_emr: bool = False,
) -> dict[str, str]:
    bucket = _settings.s3_bucket_name
    s3_uri = f"s3a://{bucket}/{s3_input_full_key}"
    env: dict[str, str] = {
        "JOB_ID": public_id,
        "S3_URI": s3_uri,
        "JOB_TYPE": job_type,
        "AWS_DEFAULT_REGION": _settings.aws_region,
        "S3_ENDPOINT_URL": _settings.s3_endpoint_url or "",
        "S3_FORCE_PATH_STYLE": "true" if _settings.s3_force_path_style else "false",
        # Subprocess Spark job imports bigquery_service; Settings must see the same warehouse config as the API.
        "GCP_PROJECT": _settings.gcp_project_id,
        "GCP_PROJECT_ID": _settings.gcp_project_id,
        "RESULTS_BACKEND": _settings.results_backend,
        "RESULTS_SQLITE_PATH": _settings.results_sqlite_path,
        "BQ_DATASET": _settings.bq_dataset,
        "BQ_SUMMARY_TABLE": _settings.bq_summary_table,
        "BQ_DETAIL_TABLE": _settings.bq_detail_table,
        "GROUP_COL": group_col,
        "VALUE_COL": value_col,
    }
    # AWS keys applied in _finalize_aws_env (merge with os.environ + strip empty placeholders).
    if for_emr:
        env["SPARK_USE_SUBMIT_MASTER"] = "true"
        env["GOOGLE_APPLICATION_CREDENTIALS"] = _settings.emr_gcp_credentials_local_path
        env["S3A_USE_INSTANCE_PROFILE"] = "true" if _settings.emr_s3_use_instance_profile else "false"
    else:
        env["SPARK_MASTER"] = _settings.spark_master
        if _settings.google_application_credentials:
            env["GOOGLE_APPLICATION_CREDENTIALS"] = _settings.google_application_credentials
    return env


def _resolve_pipeline_python_executable() -> str:
    raw = (_settings.pipeline_python_executable or "").strip()
    if not raw or raw.lower() in ("python", "python3"):
        return sys.executable
    return raw


def _finalize_aws_env(env: dict[str, str]) -> None:
    """
    Resolve AWS keys from Settings first, then the API process environment.
    Remove empty placeholders so boto3 does not see AWS_ACCESS_KEY_ID='' and raise NoCredentialsError.
    """
    ak = (_settings.aws_access_key_id or "").strip()
    sk = (_settings.aws_secret_access_key or "").strip()
    if not ak:
        ak = (os.environ.get("AWS_ACCESS_KEY_ID") or "").strip()
    if not sk:
        sk = (os.environ.get("AWS_SECRET_ACCESS_KEY") or "").strip()
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        if k in env and not (env.get(k) or "").strip():
            env.pop(k, None)
    if ak:
        env["AWS_ACCESS_KEY_ID"] = ak
    if sk:
        env["AWS_SECRET_ACCESS_KEY"] = sk


def _merged_subprocess_env(extra: dict[str, str]) -> dict[str, str]:
    merged = os.environ.copy()
    merged.update(extra)
    _finalize_aws_env(merged)
    return merged


def _missing_s3_credentials(env: dict[str, str]) -> bool:
    ak = (env.get("AWS_ACCESS_KEY_ID") or "").strip()
    sk = (env.get("AWS_SECRET_ACCESS_KEY") or "").strip()
    return not ak or not sk


async def run_pipeline_subprocess(
    public_id: str,
    s3_input_full_key: str,
    job_type: str,
    group_col: str = "VendorID",
    value_col: str = "fare_amount",
) -> None:
    script = _job_script_path()
    if not script.is_file():
        await _update_job(
            public_id,
            status=JobStatus.failed.value,
            stage="failed",
            error=f"Spark job script not found: {script}",
        )
        return

    extra = _pipeline_env(public_id, s3_input_full_key, job_type, group_col, value_col, for_emr=False)
    local_abs = s3_service.resolve_local_raw_path(s3_input_full_key)
    if local_abs:
        extra["PIPELINE_LOCAL_FILE"] = str(local_abs)
    env = _merged_subprocess_env(extra)
    if _missing_s3_credentials(env) and not local_abs:
        await _update_job(
            public_id,
            status=JobStatus.failed.value,
            stage="failed",
            error=(
                "S3 credentials missing for Spark worker. Set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY in backend/.env (MinIO: minioadmin / minioadmin), or export them "
                "in your shell. Restart uvicorn after editing .env. "
                "(Uploads must use local disk fallback, or MinIO must be running.)"
            ),
        )
        return

    py_exe = _resolve_pipeline_python_executable()

    await _update_job(
        public_id,
        status=JobStatus.running.value,
        stage="ingestion",
        stages_dict={"ingestion": "started"},
    )

    proc = await asyncio.create_subprocess_exec(
        py_exe,
        str(script),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        env=env,
        cwd=str(script.parent.parent),
    )
    _running[public_id] = proc

    assert proc.stdout is not None
    log_tail: list[str] = []
    try:
        log_tail = await _pump_stdout(proc.stdout, public_id)
        rc = await proc.wait()
    finally:
        _running.pop(public_id, None)

    if rc == 0:
        await _update_job(
            public_id,
            status=JobStatus.completed.value,
            stage="completed",
            error=None,
            stages_dict={"write_bq": "done"},
        )
    else:
        last_logs = " | ".join(log_tail[-5:]) if log_tail else "No subprocess logs captured."
        await _update_job(
            public_id,
            status=JobStatus.failed.value,
            stage="failed",
            error=f"Spark process exited with code {rc}. Last logs: {last_logs}",
        )


async def run_pipeline_emr(
    public_id: str,
    s3_input_full_key: str,
    job_type: str,
    group_col: str = "VendorID",
    value_col: str = "fare_amount",
) -> None:
    cid = (_settings.emr_cluster_id or "").strip()
    script_uri = (_settings.emr_spark_script_s3_uri or "").strip()
    if not cid or not script_uri:
        await _update_job(
            public_id,
            status=JobStatus.failed.value,
            stage="failed",
            error="EMR not configured: set EMR_CLUSTER_ID and EMR_SPARK_SCRIPT_S3_URI",
        )
        return

    env_map = _pipeline_env(public_id, s3_input_full_key, job_type, group_col, value_col, for_emr=True)
    if not _settings.emr_s3_use_instance_profile:
        _finalize_aws_env(env_map)
    bash_cmd = emr_service.build_spark_submit_bash(env_map, script_uri)

    await _update_job(
        public_id,
        status=JobStatus.running.value,
        stage="emr_pending",
        stages_dict={"emr": "submitted"},
    )

    try:
        step_id = await asyncio.to_thread(
            emr_service.submit_pyspark_step,
            cid,
            f"pipeline-{public_id[:8]}",
            bash_cmd,
        )
    except Exception as e:
        logger.exception("EMR submit failed")
        await _update_job(
            public_id,
            status=JobStatus.failed.value,
            stage="failed",
            error=f"EMR submit failed: {e}",
        )
        return

    _emr_steps[public_id] = (cid, step_id)
    await _update_job(public_id, stage="emr_running", stages_dict={"emr_step_id": step_id})

    ok, err = await emr_service.wait_for_step(
        cid,
        step_id,
        timeout_seconds=_settings.emr_step_timeout_seconds,
        poll_seconds=_settings.emr_step_poll_seconds,
    )
    _emr_steps.pop(public_id, None)

    if ok:
        await _update_job(
            public_id,
            status=JobStatus.completed.value,
            stage="completed",
            error=None,
            stages_dict={"emr": "completed"},
        )
    else:
        await _update_job(
            public_id,
            status=JobStatus.failed.value,
            stage="failed",
            error=err or "EMR step failed",
        )


async def stop_job(public_id: str) -> bool:
    if public_id in _emr_steps:
        cid, sid = _emr_steps[public_id]
        emr_service.cancel_step(cid, sid)
        _emr_steps.pop(public_id, None)
        await _update_job(public_id, status=JobStatus.stopped.value, stage="stopped")
        return True

    proc = _running.get(public_id)
    if not proc or proc.returncode is not None:
        async with async_session_factory() as session:
            result = await session.execute(select(PipelineJob).where(PipelineJob.public_id == public_id))
            job = result.scalar_one_or_none()
            if job and job.status == JobStatus.running.value:
                await _update_job(public_id, status=JobStatus.stopped.value, stage="stopped")
                return False
        return False
    proc.terminate()
    try:
        await asyncio.wait_for(proc.wait(), timeout=15)
    except asyncio.TimeoutError:
        proc.kill()
    await _update_job(public_id, status=JobStatus.stopped.value, stage="stopped")
    return True


def schedule_pipeline(
    background_tasks,
    public_id: str,
    s3_input_full_key: str,
    job_type: str,
    group_col: str = "VendorID",
    value_col: str = "fare_amount",
) -> None:
    backend = (_settings.spark_backend or "subprocess").lower()
    if backend == "emr":
        background_tasks.add_task(
            run_pipeline_emr,
            public_id,
            s3_input_full_key,
            job_type,
            group_col,
            value_col,
        )
    else:
        background_tasks.add_task(
            run_pipeline_subprocess,
            public_id,
            s3_input_full_key,
            job_type,
            group_col,
            value_col,
        )
