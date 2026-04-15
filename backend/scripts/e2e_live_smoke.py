#!/usr/bin/env python3
"""Live smoke: requires uvicorn on BASE_URL (default http://127.0.0.1:8899)."""
from __future__ import annotations

import asyncio
import os
import sys
import time
import uuid

import httpx

BASE = os.environ.get("SMOKE_BASE_URL", "http://127.0.0.1:8899").rstrip("/")
TIMEOUT = float(os.environ.get("SMOKE_TIMEOUT_SEC", "120"))


async def main() -> int:
    csv_body = b"VendorID,fare_amount\n1,10.5\n2,20.0\n"
    email = f"smoke_{uuid.uuid4().hex[:10]}@example.com"
    password = "SmokeTestPass1"

    async with httpx.AsyncClient(base_url=BASE, timeout=30.0) as client:
        h = await client.get("/api/health/system")
        print("health", h.status_code, h.json() if h.status_code == 200 else h.text)

        r = await client.post(
            "/api/auth/register",
            json={"email": email, "password": password},
        )
        if r.status_code != 201:
            print("register failed", r.status_code, r.text)
            return 1

        r = await client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        if r.status_code != 200:
            print("login failed", r.status_code, r.text)
            return 1
        token = r.json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}

        name = f"smoke_{uuid.uuid4().hex[:8]}.csv"
        r = await client.post(
            "/api/upload/file",
            headers=auth,
            files={"file": (name, csv_body, "text/csv")},
        )
        if r.status_code != 200:
            print("upload failed", r.status_code, r.text)
            return 1
        rel = r.json().get("relative_key") or name
        print("upload ok", rel)

        r = await client.post(
            "/api/pipeline/run",
            headers=auth,
            json={
                "s3_key": rel,
                "job_type": "aggregate",
                "group_col": "VendorID",
                "value_col": "fare_amount",
            },
        )
        if r.status_code != 200:
            print("pipeline run failed", r.status_code, r.text)
            return 1
        job_id = r.json()["job_id"]
        print("job", job_id)

        deadline = time.monotonic() + TIMEOUT
        status = "pending"
        while time.monotonic() < deadline:
            r = await client.get(
                "/api/pipeline/status",
                headers=auth,
                params={"job_id": job_id},
            )
            if r.status_code != 200:
                print("status error", r.status_code, r.text)
                return 1
            data = r.json()
            status = data.get("status", "")
            stage = data.get("current_stage", "")
            err = data.get("error_message")
            print("  ", status, stage, err or "")
            if status in ("completed", "failed", "stopped"):
                break
            await asyncio.sleep(2)

        if status != "completed":
            print("FAIL: job did not complete:", status)
            return 1

        print("OK: pipeline completed")
        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
