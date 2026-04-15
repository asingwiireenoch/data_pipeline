from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import get_db
from db.models import JobStatus, PipelineJob, User
from deps import get_current_user
from models.pipeline import (
    PipelineHistoryItem,
    PipelineRunRequest,
    PipelineStatusResponse,
    PipelineStopRequest,
)
from rate_limit import limiter
from services import s3_service, spark_service
from utils.logger import get_logger

router = APIRouter(tags=["pipeline"])
logger = get_logger(__name__)
_settings = get_settings()


def _full_s3_key(relative: str) -> str:
    return f"{_settings.s3_raw_prefix.rstrip('/')}/{relative.lstrip('/')}"


@router.post("/run")
@limiter.limit(_settings.rate_limit_pipeline)
async def run_pipeline(
    request: Request,
    body: PipelineRunRequest,
    background_tasks: BackgroundTasks,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    full_key = _full_s3_key(body.s3_key)

    # Verify the file actually exists in S3 before burning a job slot.
    try:
        available = [f["full_key"] for f in s3_service.list_raw_objects()]
        if full_key not in available:
            raise HTTPException(
                422,
                f"S3 key '{full_key}' not found in bucket. Upload the file first.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("S3 key validation skipped (S3 unreachable): %s", exc)

    job = PipelineJob(
        user_id=current.id,
        s3_input_key=full_key,
        job_type=body.job_type,
        status=JobStatus.pending.value,
        current_stage="queued",
        stages={"queued": True},
    )
    session.add(job)
    await session.commit()
    await session.refresh(job)

    spark_service.schedule_pipeline(
        background_tasks,
        job.public_id,
        full_key,
        body.job_type,
        group_col=body.group_col,
        value_col=body.value_col,
    )
    return {"message": "Pipeline scheduled", "job_id": job.public_id}


@router.get("/status", response_model=PipelineStatusResponse)
async def pipeline_status(
    job_id: str,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        select(PipelineJob).where(
            PipelineJob.public_id == job_id,
            PipelineJob.user_id == current.id,
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, "Job not found")
    return PipelineStatusResponse(
        job_id=job.public_id,
        status=job.status,
        current_stage=job.current_stage,
        s3_input_key=job.s3_input_key,
        job_type=job.job_type,
        error_message=job.error_message,
        stages=job.stages,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@router.get("/history", response_model=List[PipelineHistoryItem])
async def pipeline_history(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        select(PipelineJob)
        .where(PipelineJob.user_id == current.id)
        .order_by(PipelineJob.created_at.desc())
        .limit(100)
    )
    jobs = result.scalars().all()
    return [
        PipelineHistoryItem(
            job_id=j.public_id,
            status=j.status,
            current_stage=j.current_stage,
            s3_input_key=j.s3_input_key,
            job_type=j.job_type,
            created_at=j.created_at,
            updated_at=j.updated_at,
        )
        for j in jobs
    ]


@router.post("/stop")
async def stop_pipeline(
    body: PipelineStopRequest,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    result = await session.execute(
        select(PipelineJob).where(
            PipelineJob.public_id == body.job_id,
            PipelineJob.user_id == current.id,
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, "Job not found")
    stopped = await spark_service.stop_job(body.job_id)
    return {"message": "Stop requested", "terminated_process": stopped}


# ---------------------------------------------------------------------------
# Server-Sent Events: real-time job status stream
# ---------------------------------------------------------------------------
import asyncio  # noqa: E402 – local import to avoid circular at module level
import json as _json

from fastapi.responses import StreamingResponse as _SSEResponse


@router.get("/stream")
async def pipeline_stream(
    job_id: str,
    request: Request,
    token: str | None = None,
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """
    SSE endpoint: sends a ``data: {...}`` event every 2 s until the job reaches
    a terminal state (completed / failed / stopped) or the client disconnects.

    Usage (frontend):
        const es = new EventSource(`/api/pipeline/stream?job_id=<uuid>`, {withCredentials: false});
        es.onmessage = (e) => setStatus(JSON.parse(e.data));
    """
    # Confirm job belongs to user before streaming.
    initial = await session.execute(
        select(PipelineJob).where(
            PipelineJob.public_id == job_id,
            PipelineJob.user_id == current.id,
        )
    )
    if not initial.scalar_one_or_none():
        raise HTTPException(404, "Job not found")

    TERMINAL = {JobStatus.completed.value, JobStatus.failed.value, JobStatus.stopped.value}

    async def event_generator():
        from database import async_session_factory  # avoid circular at module top
        while True:
            async with async_session_factory() as db:
                row = await db.execute(
                    select(PipelineJob).where(PipelineJob.public_id == job_id)
                )
                job = row.scalar_one_or_none()
            if job is None:
                break
            payload = PipelineStatusResponse(
                job_id=job.public_id,
                status=job.status,
                current_stage=job.current_stage,
                s3_input_key=job.s3_input_key,
                job_type=job.job_type,
                error_message=job.error_message,
                stages=job.stages,
                created_at=job.created_at,
                updated_at=job.updated_at,
            )
            yield f"data: {_json.dumps(payload.model_dump(mode='json'))}\n\n"
            if job.status in TERMINAL:
                break
            await asyncio.sleep(2)

    return _SSEResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
