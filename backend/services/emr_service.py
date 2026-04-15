"""
AWS EMR: submit PySpark steps (command-runner + spark-submit) and poll / cancel.

Requires the job script uploaded to S3 (EMR_SPARK_SCRIPT_S3_URI) and a running cluster
(EMR_CLUSTER_ID). Place GCP service account JSON on the master at
EMR_GCP_CREDENTIALS_LOCAL_PATH for BigQuery inserts (client-mode driver on master).
"""
from __future__ import annotations

import asyncio
import shlex
from typing import Dict, Optional, Tuple

import boto3
from botocore.exceptions import ClientError

from config import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)
_settings = get_settings()


def _emr_client():
    return boto3.client(
        "emr",
        region_name=_settings.aws_region,
        aws_access_key_id=_settings.aws_access_key_id or None,
        aws_secret_access_key=_settings.aws_secret_access_key or None,
    )


def build_spark_submit_bash(env: Dict[str, str], script_s3_uri: str) -> str:
    """Single bash -c string: export vars then spark-submit (YARN client mode on EMR)."""
    exports = []
    for key, val in env.items():
        if val is None or val == "":
            continue
        exports.append(f"export {key}={shlex.quote(str(val))}")
    script_q = shlex.quote(script_s3_uri)
    # Client mode: driver on master; BigQuery client runs on driver after collect().
    spark_cmd = (
        "spark-submit --master yarn --deploy-mode client "
        "--conf spark.sql.shuffle.partitions=8 "
        f"{script_q}"
    )
    return " && ".join(exports + [spark_cmd])


def submit_pyspark_step(
    cluster_id: str,
    step_name: str,
    bash_command: str,
) -> str:
    client = _emr_client()
    resp = client.add_job_flow_steps(
        JobFlowId=cluster_id,
        Steps=[
            {
                "Name": step_name[:80],
                "ActionOnFailure": "CONTINUE",
                "HadoopJarStep": {
                    "Jar": "command-runner.jar",
                    "Args": ["bash", "-c", bash_command],
                },
            },
        ],
    )
    step_ids = resp.get("StepIds") or []
    if not step_ids:
        raise RuntimeError("EMR did not return StepIds")
    sid = step_ids[0]
    logger.info("Submitted EMR step %s on cluster %s", sid, cluster_id)
    return sid


def describe_step_state(cluster_id: str, step_id: str) -> Tuple[str, Optional[str]]:
    client = _emr_client()
    r = client.describe_step(ClusterId=cluster_id, StepId=step_id)
    st = r["Step"]["Status"]
    state = st["State"]
    fd = st.get("FailureDetails") or {}
    reason = fd.get("Message") or (st.get("StateChangeReason") or {}).get("Message")
    return state, reason


def cancel_step(cluster_id: str, step_id: str) -> bool:
    try:
        _emr_client().cancel_steps(ClusterId=cluster_id, StepIds=[step_id])
        return True
    except ClientError as e:
        logger.warning("cancel_steps failed: %s", e)
        return False


async def wait_for_step(
    cluster_id: str,
    step_id: str,
    *,
    timeout_seconds: int = 3600,
    poll_seconds: int = 15,
) -> Tuple[bool, Optional[str]]:
    """Poll until COMPLETED (True) or FAILED/CANCELLED (False)."""
    elapsed = 0
    while elapsed < timeout_seconds:
        state, reason = await asyncio.to_thread(describe_step_state, cluster_id, step_id)
        if state == "COMPLETED":
            return True, None
        if state in ("FAILED", "CANCELLED"):
            return False, reason or state
        await asyncio.sleep(poll_seconds)
        elapsed += poll_seconds
    return False, "EMR step timed out"
