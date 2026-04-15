"""
FastAPI entry point: distributed pipeline API (S3 → Spark → BigQuery) + dashboard backend.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

import db.models  # noqa: F401 — register ORM metadata
from config import get_settings
from database import init_db
from middleware.cors_middleware import allowed_origins
from rate_limit import limiter
from routers import auth, health, pipeline, results, upload
from services import bigquery_service
from utils.logger import get_logger

logger = get_logger(__name__)
_settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    try:
        bigquery_service.ensure_dataset_and_tables()
        logger.info("BigQuery dataset/tables ready.")
    except Exception as e:
        logger.warning("BigQuery bootstrap skipped (configure GCP to enable): %s", e)
    yield


app = FastAPI(title=_settings.app_name, lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(SlowAPIMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


app.include_router(auth.router, prefix="/api/auth")
app.include_router(upload.router, prefix="/api/upload")
app.include_router(pipeline.router, prefix="/api/pipeline")
app.include_router(results.router, prefix="/api/results")
app.include_router(health.router, prefix="/api/health")


@app.get("/")
async def root():
    return {
        "service": _settings.app_name,
        "docs": "/docs",
        "health": "/api/health/system",
    }
