"""
Pipeline endpoint tests: run, status, history, stop.
"""
from unittest.mock import patch

import pytest
import pytest_asyncio
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


@pytest.fixture
def mock_s3_list():
    with patch("routers.pipeline.s3_service.list_raw_objects") as m:
        m.return_value = [{"full_key": "raw/trips_sample.csv"}]
        yield m


@pytest.fixture
def mock_spark_schedule():
    with patch("routers.pipeline.spark_service.schedule_pipeline") as m:
        yield m


async def test_run_pipeline_success(
    client: AsyncClient,
    auth_headers: dict,
    mock_s3_list,
    mock_spark_schedule,
):
    payload = {
        "s3_key": "trips_sample.csv",
        "job_type": "aggregate",
        "group_col": "VendorID",
        "value_col": "fare_amount",
    }
    resp = await client.post("/api/pipeline/run", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "job_id" in data
    assert data["message"] == "Pipeline scheduled"


async def test_run_pipeline_file_not_found(
    client: AsyncClient,
    auth_headers: dict,
    mock_s3_list,
):
    payload = {
        "s3_key": "does_not_exist.csv",
        "job_type": "aggregate",
        "group_col": "VendorID",
        "value_col": "fare_amount",
    }
    resp = await client.post("/api/pipeline/run", json=payload, headers=auth_headers)
    assert resp.status_code == 422
    assert "not found in bucket" in resp.json()["detail"]


@pytest_asyncio.fixture
async def sample_job(client: AsyncClient, auth_headers: dict, mock_s3_list, mock_spark_schedule):
    payload = {
        "s3_key": "trips_sample.csv",
        "job_type": "aggregate",
        "group_col": "VendorID",
        "value_col": "fare_amount",
    }
    resp = await client.post("/api/pipeline/run", json=payload, headers=auth_headers)
    return resp.json()["job_id"]


async def test_pipeline_status(client: AsyncClient, auth_headers: dict, sample_job: str):
    resp = await client.get(f"/api/pipeline/status?job_id={sample_job}", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["job_id"] == sample_job
    assert data["status"] == "pending"


async def test_pipeline_history(client: AsyncClient, auth_headers: dict, sample_job: str):
    resp = await client.get("/api/pipeline/history", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["job_id"] == sample_job


async def test_pipeline_stop(client: AsyncClient, auth_headers: dict, sample_job: str):
    with patch("routers.pipeline.spark_service.stop_job") as m_stop:
        m_stop.return_value = True
        resp = await client.post("/api/pipeline/stop", json={"job_id": sample_job}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["message"] == "Stop requested"
