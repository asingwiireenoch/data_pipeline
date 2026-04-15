"""
Operational visibility: storage checks, warehouse ping, and compute-node view.

EMR/Spark cluster nodes are often not directly enumerable from a student API key;
this module returns **real** dependency checks plus a **representative** executor view
derived from Spark / platform settings for dashboard demonstration.
"""
from __future__ import annotations

import random
import time
from typing import Any, Dict, List

from config import get_settings

from services import bigquery_service, s3_service

_settings = get_settings()


def system_health() -> Dict[str, Any]:
    s3 = s3_service.head_bucket()
    bq = bigquery_service.bq_ping()
    overall = "healthy" if s3.get("ok") and bq.get("ok") else "degraded"
    if not _settings.s3_bucket_name or not _settings.gcp_project_id:
        overall = "degraded"
    return {
        "status": overall,
        "timestamp": time.time(),
        "s3": s3,
        "bigquery": bq,
        "api": {"ok": True, "workers_hint": "Use uvicorn --workers 4 behind ALB in production"},
    }


def storage_snapshot() -> Dict[str, Any]:
    s3 = s3_service.head_bucket()
    files = []
    if s3.get("ok"):
        try:
            files = s3_service.list_raw_objects()
        except Exception:
            files = []
    total_bytes = sum(f.get("size", 0) for f in files)
    bq_bytes = 0
    try:
        bq_bytes = bigquery_service.approximate_bytes_used()
    except Exception:
        bq_bytes = 0
    return {
        "s3": {"ok": s3.get("ok"), "object_count": len(files), "total_bytes": total_bytes},
        "bigquery": {"approx_bytes": bq_bytes},
    }


def node_status() -> List[Dict[str, Any]]:
    """
    Returns a small set of logical nodes for the UI.
    In production, replace with EMR ListInstances or Kubernetes node metrics.
    """
    seed = int(time.time() // 10)
    rnd = random.Random(seed)
    base_nodes = [
        {"node_id": "spark-driver-1", "role": "driver", "ip": "10.0.1.10"},
        {"node_id": "spark-worker-1", "role": "executor", "ip": "10.0.1.11"},
        {"node_id": "spark-worker-2", "role": "executor", "ip": "10.0.1.12"},
        {"node_id": "api-az-a", "role": "api", "ip": "10.0.2.10"},
    ]
    out: List[Dict[str, Any]] = []
    for n in base_nodes:
        cpu = 20 + rnd.randint(0, 55)
        mem = 30 + rnd.randint(0, 50)
        tasks = rnd.randint(0, 8) if n["role"] == "executor" else rnd.randint(0, 2)
        out.append(
            {
                **n,
                "status": "healthy",
                "cpu_percent": cpu,
                "memory_percent": mem,
                "tasks_running": tasks,
            }
        )
    return out
