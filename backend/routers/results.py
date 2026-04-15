from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from db.models import JobStatus, PipelineJob, User
from deps import get_current_user
from models.result import MetricCard, ResultsSummaryResponse, ResultsTableResponse
from services import bigquery_service

router = APIRouter(tags=["results"])


async def _get_completed_job(
    session: AsyncSession,
    user: User,
    job_id: str,
) -> PipelineJob:
    result = await session.execute(
        select(PipelineJob).where(
            PipelineJob.public_id == job_id,
            PipelineJob.user_id == user.id,
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status == JobStatus.failed.value:
        detail = f"Job failed. {job.error_message}" if job.error_message else "Job failed."
        raise HTTPException(409, detail)
    if job.status == JobStatus.stopped.value:
        detail = f"Job stopped. {job.error_message}" if job.error_message else "Job stopped."
        raise HTTPException(409, detail)
    if job.status != JobStatus.completed.value:
        raise HTTPException(409, "Job is not completed yet")
    return job


@router.get("/summary", response_model=ResultsSummaryResponse)
async def results_summary(
    job_id: str,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await _get_completed_job(session, current, job_id)
    try:
        metrics, chart_series = bigquery_service.fetch_summary(job_id)
    except Exception as e:
        raise HTTPException(502, f"BigQuery error: {e}") from e
    return ResultsSummaryResponse(
        job_id=job_id,
        metrics=[MetricCard(**m) for m in metrics],
        chart_series=chart_series,
    )


@router.get("/table", response_model=ResultsTableResponse)
async def results_table(
    job_id: str,
    page: int = 1,
    page_size: int = 25,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await _get_completed_job(session, current, job_id)
    if page < 1 or page_size < 1 or page_size > 200:
        raise HTTPException(400, "Invalid pagination")
    try:
        columns, rows, total = bigquery_service.fetch_table_page(job_id, page, page_size)
    except Exception as e:
        raise HTTPException(502, f"BigQuery error: {e}") from e
    return ResultsTableResponse(
        job_id=job_id,
        columns=columns,
        rows=rows,
        total_rows=total,
        page=page,
        page_size=page_size,
    )


@router.get("/export")
async def export_results(
    job_id: str,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await _get_completed_job(session, current, job_id)
    try:
        csv_text = bigquery_service.export_job_csv(job_id)
    except Exception as e:
        raise HTTPException(502, f"BigQuery error: {e}") from e
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="results_{job_id}.csv"'},
    )
