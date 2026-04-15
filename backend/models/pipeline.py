from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PipelineRunRequest(BaseModel):
    """Trigger body: S3 object key under raw prefix, plus processing profile."""

    s3_key: str = Field(..., description="Key in S3 raw prefix, e.g. trips_sample.csv")
    job_type: str = Field(
        default="aggregate",
        description="aggregate | filter | wordcount (wordcount for text/json columns)",
    )
    group_col: str = Field(default="VendorID", description="CSV column to group by (e.g. VendorID, PULocationID)")
    value_col: str = Field(
        default="fare_amount",
        description="Numeric column for AVG (e.g. fare_amount, trip_distance)",
    )


class PipelineStatusResponse(BaseModel):
    job_id: str
    status: str
    current_stage: str
    s3_input_key: str
    job_type: str
    error_message: Optional[str] = None
    stages: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class PipelineStopRequest(BaseModel):
    job_id: str


class PipelineHistoryItem(BaseModel):
    job_id: str
    status: str
    current_stage: str
    s3_input_key: str
    job_type: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
