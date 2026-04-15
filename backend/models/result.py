from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class MetricCard(BaseModel):
    name: str
    value: float
    unit: Optional[str] = None


class ResultsSummaryResponse(BaseModel):
    job_id: str
    metrics: List[MetricCard]
    chart_series: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description="Named series for Recharts, e.g. bar chart categories",
    )


class ResultRow(BaseModel):
    row: Dict[str, Any]


class ResultsTableResponse(BaseModel):
    job_id: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    total_rows: int
    page: int
    page_size: int


class ExportQuery(BaseModel):
    job_id: str
