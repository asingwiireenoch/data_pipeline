#!/usr/bin/env python3
"""
Generate a full professional project report as PDF (DSC3219 / AutoStream).
Run: python generate_project_report_pdf.py
Output: docs/AutoStream_Project_Full_Report.pdf
"""
from __future__ import annotations

import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT_DIR = Path(__file__).resolve().parent / "docs"
OUT_PDF = OUT_DIR / "AutoStream_Project_Full_Report.pdf"

# Optional: Trebuchet MS per course SRS (Windows)
_WIN_FONT_DIR = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
_TREBUC_FILES = [
    ("Trebuchet", _WIN_FONT_DIR / "trebuc.ttf"),
    ("Trebuchet-Bold", _WIN_FONT_DIR / "trebucbd.ttf"),
]


def _register_fonts() -> tuple[str, str]:
    body_font = "Helvetica"
    bold_font = "Helvetica-Bold"
    for name, path in _TREBUC_FILES:
        if path.is_file():
            try:
                pdfmetrics.registerFont(TTFont(name, str(path)))
            except Exception:
                continue
    if "Trebuchet" in pdfmetrics.getRegisteredFontNames():
        body_font = "Trebuchet"
    if "Trebuchet-Bold" in pdfmetrics.getRegisteredFontNames():
        bold_font = "Trebuchet-Bold"
    return body_font, bold_font


def _styles(body_font: str, bold_font: str) -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title",
            parent=base["Heading1"],
            fontName=bold_font,
            fontSize=22,
            leading=28,
            spaceAfter=12,
            alignment=1,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base["Normal"],
            fontName=body_font,
            fontSize=12,
            leading=18,
            alignment=1,
            spaceAfter=24,
            textColor=colors.HexColor("#333333"),
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName=bold_font,
            fontSize=14,
            leading=20,
            spaceBefore=16,
            spaceAfter=10,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName=bold_font,
            fontSize=12,
            leading=16,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName=body_font,
            fontSize=12,
            leading=18,
            alignment=TA_JUSTIFY,
            spaceAfter=10,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["Normal"],
            fontName=body_font,
            fontSize=12,
            leading=18,
            leftIndent=18,
            bulletIndent=8,
            spaceAfter=6,
        ),
        "meta": ParagraphStyle(
            "meta",
            parent=base["Normal"],
            fontName=body_font,
            fontSize=11,
            leading=16,
            alignment=1,
        ),
    }


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    # Escape XML for ReportLab
    t = (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return Paragraph(t, style)


def _box(
    d: Drawing,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str = "",
    fill=colors.whitesmoke,
) -> None:
    d.add(
        Rect(
            x,
            y,
            w,
            h,
            strokeColor=colors.HexColor("#4A4A4A"),
            fillColor=fill,
            strokeWidth=1,
        )
    )
    d.add(String(x + 6, y + h - 16, title, fontName="Helvetica-Bold", fontSize=9))
    if subtitle:
        d.add(String(x + 6, y + h - 30, subtitle, fontName="Helvetica", fontSize=8))


def _arrow(d: Drawing, x1: float, y1: float, x2: float, y2: float, label: str = "") -> None:
    d.add(Line(x1, y1, x2, y2, strokeColor=colors.HexColor("#1F6FEB"), strokeWidth=1.4))
    if x2 >= x1:
        head = Polygon(
            [x2, y2, x2 - 6, y2 + 3, x2 - 6, y2 - 3],
            strokeColor=colors.HexColor("#1F6FEB"),
            fillColor=colors.HexColor("#1F6FEB"),
        )
    else:
        head = Polygon(
            [x2, y2, x2 + 6, y2 + 3, x2 + 6, y2 - 3],
            strokeColor=colors.HexColor("#1F6FEB"),
            fillColor=colors.HexColor("#1F6FEB"),
        )
    d.add(head)
    if label:
        d.add(String((x1 + x2) / 2 - 22, (y1 + y2) / 2 + 5, label, fontName="Helvetica", fontSize=7))


def _architecture_diagram() -> Drawing:
    d = Drawing(500, 180)
    _box(d, 20, 95, 130, 55, "Client Tier", "React SPA (Vite)", colors.HexColor("#EAF3FF"))
    _box(d, 185, 95, 130, 55, "API Tier", "FastAPI + JWT + SSE", colors.HexColor("#FFF7E6"))
    _box(d, 350, 95, 130, 55, "Storage Tier", "S3 / MinIO", colors.HexColor("#F0FCEB"))
    _box(d, 185, 20, 130, 50, "Compute Tier", "Spark / EMR", colors.HexColor("#F5EDFF"))
    _box(d, 350, 20, 130, 50, "Analytics Tier", "BigQuery / SQLite", colors.HexColor("#FFEFF3"))

    _arrow(d, 150, 122, 185, 122, "REST")
    _arrow(d, 315, 122, 350, 122, "S3 API")
    _arrow(d, 250, 95, 250, 70, "dispatch")
    _arrow(d, 315, 45, 350, 45, "write/read")
    _arrow(d, 185, 112, 150, 112, "SSE status")
    d.add(String(20, 164, "Figure 1. High-level system architecture", fontName="Helvetica-Bold", fontSize=9))
    return d


def _pipeline_flow_diagram() -> Drawing:
    d = Drawing(500, 190)
    _box(d, 20, 110, 95, 45, "1. Upload", "CSV/JSON/Parquet", colors.HexColor("#EAF3FF"))
    _box(d, 140, 110, 95, 45, "2. Raw Storage", "s3://bucket/raw", colors.HexColor("#F0FCEB"))
    _box(d, 260, 110, 95, 45, "3. Run Job", "group + value cols", colors.HexColor("#FFF7E6"))
    _box(d, 380, 110, 95, 45, "4. Spark Stage", "map/shuffle/reduce", colors.HexColor("#F5EDFF"))
    _box(d, 380, 35, 95, 45, "5. Persist", "BQ summary + detail", colors.HexColor("#FFEFF3"))
    _box(d, 260, 35, 95, 45, "6. Results API", "summary/table/CSV", colors.HexColor("#EAF3FF"))
    _box(d, 140, 35, 95, 45, "7. Dashboard", "charts + pagination", colors.HexColor("#EAF3FF"))

    _arrow(d, 115, 132, 140, 132)
    _arrow(d, 235, 132, 260, 132)
    _arrow(d, 355, 132, 380, 132)
    _arrow(d, 427, 110, 427, 80)
    _arrow(d, 380, 57, 355, 57)
    _arrow(d, 260, 57, 235, 57)
    _arrow(d, 140, 57, 115, 57, "SSE/REST")
    d.add(String(20, 170, "Figure 2. End-to-end pipeline flow", fontName="Helvetica-Bold", fontSize=9))
    return d


def _deployment_diagram() -> Drawing:
    d = Drawing(500, 200)
    d.add(String(20, 182, "Figure 3. Deployment topology (local and cloud option)", fontName="Helvetica-Bold", fontSize=9))

    _box(d, 20, 115, 145, 55, "User Browser", "UI on :8123 or hosted", colors.HexColor("#EAF3FF"))
    _box(d, 190, 115, 145, 55, "Backend Container", "FastAPI :8000", colors.HexColor("#FFF7E6"))
    _box(d, 360, 115, 120, 55, "MinIO", ":9000 / :9001", colors.HexColor("#F0FCEB"))
    _box(d, 190, 35, 145, 55, "Spark Runtime", "subprocess or EMR", colors.HexColor("#F5EDFF"))
    _box(d, 360, 35, 120, 55, "BigQuery", "dataset/tables", colors.HexColor("#FFEFF3"))

    _arrow(d, 165, 142, 190, 142, "HTTPS")
    _arrow(d, 335, 142, 360, 142, "S3")
    _arrow(d, 262, 115, 262, 90, "job")
    _arrow(d, 335, 62, 360, 62, "warehouse")
    _arrow(d, 190, 132, 165, 132, "JSON + SSE")
    return d


def _screenshot_placeholder(
    title: str,
    caption: str,
    width: float = 500,
    height: float = 185,
) -> Drawing:
    d = Drawing(width, height)
    d.add(
        Rect(
            8,
            24,
            width - 16,
            height - 34,
            strokeColor=colors.HexColor("#666666"),
            fillColor=colors.HexColor("#F9F9F9"),
            strokeWidth=1.2,
        )
    )
    # Dashed cross lines to indicate image insertion area
    d.add(
        Line(
            12,
            28,
            width - 12,
            height - 14,
            strokeColor=colors.HexColor("#A0A0A0"),
            strokeWidth=1,
            strokeDashArray=[4, 3],
        )
    )
    d.add(
        Line(
            12,
            height - 14,
            width - 12,
            28,
            strokeColor=colors.HexColor("#A0A0A0"),
            strokeWidth=1,
            strokeDashArray=[4, 3],
        )
    )
    d.add(String(14, height - 12, title, fontName="Helvetica-Bold", fontSize=9))
    d.add(
        String(
            14,
            10,
            f"Placeholder: {caption}",
            fontName="Helvetica-Oblique",
            fontSize=8,
            fillColor=colors.HexColor("#444444"),
        )
    )
    return d


def build_story(styles: dict) -> list:
    s = styles
    story: list = []

    story.append(Spacer(1, 2.5 * cm))
    story.append(_p("AutoStream", s["title"]))
    story.append(
        _p(
            "Distributed Data Processing Pipeline &mdash; Full Project Report",
            s["subtitle"],
        )
    )
    story.append(_p("Course: DSC3219 &mdash; Cloud and Distributed Computing", s["meta"]))
    story.append(_p("Document version: 1.0 &nbsp;&nbsp;|&nbsp;&nbsp; April 2026", s["meta"]))
    story.append(Spacer(1, 0.8 * cm))
    story.append(
        _p(
            "This report consolidates requirements, architecture, implementation, deployment, "
            "and quality attributes for the AutoStream (Distributed Pipeline Application) project.",
            s["body"],
        )
    )
    story.append(PageBreak())

    # Table of contents
    story.append(_p("Table of contents", s["h1"]))
    toc = [
        "1. Executive summary",
        "2. Introduction and purpose",
        "3. Scope, goals, and stakeholders",
        "4. System architecture",
        "5. Technology stack",
        "6. Functional description by module",
        "7. Data processing and pipeline execution",
        "8. Results storage (BigQuery and SQLite)",
        "9. Non-functional requirements",
        "10. Security and operations",
        "11. Deployment and environments",
        "12. Testing and validation",
        "13. Risks, constraints, and future work",
        "14. Conclusion",
        "15. References",
        "Appendix A. REST API surface (summary)",
        "Appendix B. Functional requirements (SRS alignment)",
        "Appendix C. Repository layout (principal paths)",
    ]
    for line in toc:
        story.append(_p(line, s["body"]))
    story.append(PageBreak())

    story.append(_p("1. Executive summary", s["h1"]))
    story.append(
        _p(
            "AutoStream is a web-based pipeline console that demonstrates cloud-oriented patterns: "
            "ingest of datasets into S3-compatible object storage, distributed batch processing with "
            "Apache Spark (local subprocess or AWS EMR), and persistence of aggregated metrics and detail "
            "rows for analytics. A React single-page application provides upload, pipeline control, "
            "real-time job status via Server-Sent Events (SSE), charts, and paginated results. "
            "The FastAPI backend exposes REST APIs, JWT authentication, rate limiting, and health checks. "
            "The implementation aligns with the Software Requirements Specification (Milestone One) for "
            "DSC3219 while supporting practical local development via Docker Compose and optional cloud "
            "deployment (e.g. Render).",
            s["body"],
        )
    )

    story.append(_p("2. Introduction and purpose", s["h1"]))
    story.append(
        _p(
            "The project addresses the need for a reproducible, end-to-end demonstration of distributed "
            "storage, parallel batch computation, and analytical persistence. The baseline SRS defines "
            "functional requirements for authentication, object storage I/O, pipeline orchestration, "
            "warehouse-backed results, and operational visibility. This report describes how the "
            "codebase realizes those requirements and documents constraints relevant to coursework "
            "and demonstration scenarios.",
            s["body"],
        )
    )

    story.append(_p("3. Scope, goals, and stakeholders", s["h1"]))
    story.append(_p("3.1 In scope", s["h2"]))
    bullets_in = [
        "Web-based pipeline console for authenticated users.",
        "Input stage: upload and list objects in distributed object storage (MinIO, AWS S3, or compatible).",
        "Processing stage: batch jobs (aggregate and related types) via PySpark with optional EMR dispatch.",
        "Result stage: summary metrics and detail rows; primary backend Google BigQuery with SQLite fallback for offline development.",
        "Health endpoints and rate limiting for API protection.",
    ]
    for b in bullets_in:
        story.append(Paragraph(f"&bull; {b.replace('&', '&amp;')}", s["bullet"]))
    story.append(_p("3.2 Out of scope (current release)", s["h2"]))
    bullets_out = [
        "Primary real-time streaming ingestion (Kafka/Kinesis) as the main path.",
        "Multi-tenant billing, chargeback, or production SLA guarantees.",
        "Replacement of institution-wide identity management; application-level JWT security is documented.",
    ]
    for b in bullets_out:
        story.append(Paragraph(f"&bull; {b.replace('&', '&amp;')}", s["bullet"]))

    story.append(_p("3.3 System goals (summary)", s["h2"]))
    goals = [
        ("G-1", "Single console for upload &rarr; storage &rarr; processing &rarr; results."),
        ("G-2", "Demonstrate distributed storage and parallel batch processing (MapReduce-style aggregation)."),
        ("G-3", "Persist aggregated outputs in an analytical warehouse (BigQuery) for SQL analytics."),
        ("G-4", "Enforce authenticated access to uploads, jobs, and results."),
        ("G-5", "Remain deployable via container composition for repeatable demos."),
    ]
    gdata = [["ID", "Goal"]] + [[a, b] for a, b in goals]
    gt = Table(gdata, colWidths=[2 * cm, 13 * cm])
    gt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")),
                ("FONTNAME", (0, 0), (-1, 0), s["h2"].fontName),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(Spacer(1, 6))
    story.append(gt)
    story.append(Spacer(1, 10))

    story.append(_p("4. System architecture", s["h1"]))
    story.append(
        _p(
            "The system follows a three-tier style: <b>client</b> (React SPA), <b>server</b> (FastAPI), "
            "and <b>infrastructure</b> (object storage, Spark runtime, BigQuery or SQLite). The backend "
            "orchestrates jobs, updates relational job state (SQLAlchemy with async SQLite or Postgres URL), "
            "streams coarse pipeline stages from worker stdout, and serves results from the configured "
            "results backend. CORS and security headers are applied at the HTTP layer.",
            s["body"],
        )
    )
    story.append(
        _p(
            "Logical flow: user authenticates &rarr; uploads file to raw prefix in bucket &rarr; starts "
            "pipeline with job type and column mapping &rarr; Spark reads S3/S3A data, performs "
            "grouped aggregation &rarr; results written to BigQuery tables (or SQLite path) &rarr; UI "
            "polls or streams status and renders charts and tables.",
            s["body"],
        )
    )
    story.append(Spacer(1, 6))
    story.append(_architecture_diagram())
    story.append(Spacer(1, 8))

    story.append(_p("5. Technology stack", s["h1"]))
    stack_rows = [
        ["Layer", "Technologies"],
        ["Frontend", "React (Vite), Recharts, Tailwind-style UI components, SSE client"],
        ["API", "FastAPI, Pydantic, Uvicorn, SlowAPI rate limits, python-jose JWT"],
        ["Persistence (app)", "SQLAlchemy 2.x async, aiosqlite; optional Postgres (DATABASE_URL)"],
        ["Object storage", "boto3; S3 API; MinIO or AWS S3"],
        ["Warehouse", "google-cloud-bigquery; optional SQLite results store"],
        ["Processing", "PySpark job script; subprocess or EMR step submission"],
        ["Deployment", "Docker, Docker Compose; Render blueprint (render.yaml)"],
    ]
    st = Table(stack_rows, colWidths=[4 * cm, 11 * cm])
    st.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")),
                ("FONTNAME", (0, 0), (-1, 0), s["h2"].fontName),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(st)
    story.append(Spacer(1, 10))

    story.append(_p("6. Functional description by module", s["h1"]))
    story.append(_p("6.1 Authentication (<tt>/api/auth</tt>)", s["h2"]))
    story.append(
        _p(
            "Registration and login issue signed JWTs; protected routes require a valid token. Passwords "
            "are hashed (passlib/bcrypt). Profile endpoint exposes the current user context.",
            s["body"],
        )
    )
    story.append(
        _screenshot_placeholder(
            "Screenshot S1: Login / Register Screen",
            "Insert UI screenshot showing authentication page (tabs, fields, and Sign in/Register action).",
        )
    )
    story.append(Spacer(1, 8))
    story.append(_p("6.2 Upload (<tt>/api/upload</tt>)", s["h2"]))
    story.append(
        _p(
            "Authenticated users upload CSV/JSON/Parquet (per configuration) to the configured bucket "
            "under a raw prefix. Listing and optional deletion support pipeline input management. "
            "Upload rate limits reduce abuse.",
            s["body"],
        )
    )
    story.append(
        _screenshot_placeholder(
            "Screenshot S2: Upload Dataset",
            "Insert screenshot of upload page with selected file and upload/list controls visible.",
        )
    )
    story.append(Spacer(1, 8))
    story.append(_p("6.3 Pipeline (<tt>/api/pipeline</tt>)", s["h2"]))
    story.append(
        _p(
            "Users start jobs referencing an existing object key, job type, and columns. The API verifies "
            "the object exists when storage is reachable, creates a <tt>PipelineJob</tt> record, and "
            "schedules Spark execution. Status, history, SSE stream, and stop requests support the UI.",
            s["body"],
        )
    )
    story.append(
        _screenshot_placeholder(
            "Screenshot S3: Pipeline Execution",
            "Insert screenshot of pipeline page showing run form and real-time status/stage updates.",
        )
    )
    story.append(Spacer(1, 8))
    story.append(_p("6.4 Results (<tt>/api/results</tt>)", s["h2"]))
    story.append(
        _p(
            "Completed jobs expose summary metrics, chart-oriented series, paginated detail rows, and "
            "CSV export where implemented. Errors are explicit when jobs are incomplete or warehouse "
            "reads fail.",
            s["body"],
        )
    )
    story.append(
        _screenshot_placeholder(
            "Screenshot S4: Results Dashboard",
            "Insert screenshot showing charts, summary metrics, and paginated detail table.",
        )
    )
    story.append(Spacer(1, 8))
    story.append(_p("6.5 Health (<tt>/api/health</tt>)", s["h2"]))
    story.append(
        _p(
            "System health reports connectivity checks for storage and warehouse to support operations "
            "and demonstration readiness.",
            s["body"],
        )
    )
    story.append(
        _screenshot_placeholder(
            "Screenshot S5: System Health",
            "Insert screenshot of health page or endpoint output with storage/warehouse status.",
        )
    )
    story.append(Spacer(1, 8))

    story.append(_p("7. Data processing and pipeline execution", s["h1"]))
    story.append(
        _p(
            "The PySpark job reads data from S3 URIs (S3A for Spark), with boto3 download fallback for "
            "certain paths. It emits <tt>PIPELINE_STAGE</tt> and <tt>PIPELINE_LOG</tt> lines consumed by "
            "the backend to update job stages. A Python aggregate fallback exists for bounded datasets "
            "when Spark is unavailable, preserving demonstrability (per NFR-REL-03). For AWS EMR, the "
            "backend can submit spark-submit steps and poll completion; S3 access may use the instance "
            "profile when configured.",
            s["body"],
        )
    )
    story.append(Spacer(1, 6))
    story.append(_pipeline_flow_diagram())
    story.append(Spacer(1, 8))

    story.append(_p("8. Results storage (BigQuery and SQLite)", s["h1"]))
    story.append(
        _p(
            "<b>BigQuery:</b> On startup, the API attempts to ensure dataset and tables (configurable "
            "names). Completed jobs load summary and detail rows suitable for analytics and dashboard "
            "visualization. <b>SQLite:</b> The README documents a local default for aggregated results in "
            "some configurations; <tt>RESULTS_BACKEND</tt> selects behavior. Docker Compose may set "
            "BigQuery with a mounted service account for cloud-integrated demos.",
            s["body"],
        )
    )

    story.append(_p("9. Non-functional requirements", s["h1"]))
    story.append(
        _p(
            "<b>Security:</b> JWT signing with configurable secret; hashed passwords; credentials via "
            "environment; security headers; CORS restricted to declared origins in production. "
            "<b>Usability:</b> Structured navigation (dashboard, upload, pipeline, results), job status "
            "and errors surfaced in UI, theme support where implemented. <b>Reliability:</b> Terminal "
            "job states and error messages; SSE behavior tolerant of disconnects. <b>Performance:</b> "
            "Rate limits on upload and pipeline; capped page sizes for result queries. "
            "<b>Maintainability:</b> Externalized configuration with <tt>.env.example</tt> templates; "
            "containerized services.",
            s["body"],
        )
    )

    story.append(_p("10. Security and operations", s["h1"]))
    story.append(
        _p(
            "Secrets must not be committed: JWT <tt>secret_key</tt>, cloud keys, and service account "
            "JSON belong in environment variables or secret managers. The repository should use example "
            "templates only. HTTPS is recommended in production. Administrators configure buckets, "
            "datasets, and EMR identifiers for distributed runs.",
            s["body"],
        )
    )

    story.append(_p("11. Deployment and environments", s["h1"]))
    story.append(
        _p(
            "<b>Local:</b> <tt>docker compose up --build</tt> brings up MinIO, backend, and frontend; "
            "backend API docs at port 8000; frontend mapped per compose (e.g. host port 8123). "
            "<b>Render:</b> <tt>render.yaml</tt> defines Docker web services for API and UI with health "
            "check path <tt>/api/health/system</tt>. Environment variables for secrets are set in the "
            "dashboard. <b>EMR:</b> Optional distributed Spark by uploading the job script to S3 and "
            "setting <tt>SPARK_BACKEND=emr</tt> with cluster id and script URI.",
            s["body"],
        )
    )
    story.append(Spacer(1, 6))
    story.append(_deployment_diagram())
    story.append(Spacer(1, 8))
    story.append(
        _screenshot_placeholder(
            "Screenshot S6: Running Services / Deployment View",
            "Insert screenshot of running containers/services (Docker desktop, logs, or cloud dashboard).",
        )
    )
    story.append(Spacer(1, 8))

    story.append(_p("12. Testing and validation", s["h1"]))
    story.append(
        _p(
            "Backend tests use pytest with HTTPX against the API (auth, upload, pipeline dispatch). "
            "PySpark execution is validated end-to-end through the application. SRS validation criteria "
            "map demo and test evidence to requirement IDs (authentication, storage, pipeline, results, "
            "security configuration).",
            s["body"],
        )
    )

    story.append(_p("13. Risks, constraints, and future work", s["h1"]))
    story.append(
        _p(
            "<b>Constraints:</b> BigQuery usage may be limited by GCP billing and free tier; write "
            "strategy must match supported APIs. MinIO often requires path-style addressing and explicit "
            "endpoint URLs. <b>Future work:</b> streaming ingestion path, stronger multi-tenancy, "
            "automated CI for tests and image builds, and expanded job types beyond aggregation.",
            s["body"],
        )
    )

    story.append(_p("14. Conclusion", s["h1"]))
    story.append(
        _p(
            "AutoStream delivers a coherent distributed pipeline story: S3-compatible landing zone, "
            "Spark-based batch processing with optional EMR scale-out, and analytical persistence with a "
            "modern API and UI. The design balances coursework clarity with realistic cloud integration "
            "points and documented non-functional qualities.",
            s["body"],
        )
    )

    story.append(_p("15. References", s["h1"]))
    refs = [
        "Course: DSC3219 Cloud and Distributed Computing &mdash; project-based assessment (Easter 2026).",
        "Project documentation: README.md, docs/MILESTONE_01_SRS.md, backend/.env.example, frontend/.env.example.",
        "Google Cloud. BigQuery documentation. https://cloud.google.com/bigquery/docs",
        "MinIO Project. MinIO Object Storage documentation. https://min.io/docs/",
        "FastAPI documentation. https://fastapi.tiangolo.com/",
        "Apache Spark documentation. https://spark.apache.org/docs/latest/",
    ]
    for i, r in enumerate(refs, 1):
        story.append(_p(f"{i}. {r}", s["body"]))

    story.append(PageBreak())
    story.append(_p("Appendix A &mdash; REST API surface (summary)", s["h1"]))
    story.append(
        _p(
            "OpenAPI documentation is available at <tt>/docs</tt> when the server runs. The following "
            "table summarizes primary route prefixes implemented in <tt>main.py</tt>.",
            s["body"],
        )
    )
    api_rows = [
        ["Prefix", "Purpose"],
        ["/api/auth", "register, login, current user (/me)"],
        ["/api/upload", "multipart upload, list/delete objects in raw namespace"],
        ["/api/pipeline", "run job, status, history, SSE stream, stop"],
        ["/api/results", "summary, detail pages, CSV export for completed jobs"],
        ["/api/health", "system, nodes, storage diagnostics"],
        ["/", "service metadata and links to docs and health"],
    ]
    at = Table(api_rows, colWidths=[4.2 * cm, 10.8 * cm])
    at.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")),
                ("FONTNAME", (0, 0), (-1, 0), s["h2"].fontName),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(at)
    story.append(Spacer(1, 10))

    story.append(_p("Appendix B &mdash; Functional requirements (SRS alignment)", s["h1"]))
    story.append(
        _p(
            "The following condensed matrix maps Software Requirements Specification identifiers to "
            "capabilities. Full wording appears in <tt>docs/MILESTONE_01_SRS.md</tt>.",
            s["body"],
        )
    )
    fr_rows = [
        ["Area", "IDs", "Capability"],
        ["Auth", "FR-AUTH-01&ndash;04", "Register, login, JWT, protected routes"],
        ["Storage", "FR-IN-01&ndash;04", "Upload, list, delete, validation"],
        ["Pipeline", "FR-PROC-01&ndash;07", "Run job, verify S3, worker stages, status, history, SSE, stop"],
        ["Results", "FR-RES-01&ndash;05", "Warehouse writes, summary, pagination, CSV, errors"],
        ["Ops", "FR-OPS-01&ndash;02", "Health endpoint, rate limiting"],
    ]
    ft = Table(fr_rows, colWidths=[2.2 * cm, 3.3 * cm, 9.5 * cm])
    ft.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")),
                ("FONTNAME", (0, 0), (-1, 0), s["h2"].fontName),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(ft)
    story.append(Spacer(1, 8))
    story.append(_p("Non-functional themes: security (NFR-SEC), usability (NFR-USE), reliability (NFR-REL), performance (NFR-PERF), maintainability (NFR-MAIN).", s["body"]))

    story.append(_p("Appendix C &mdash; Repository layout (principal paths)", s["h1"]))
    layout_lines = [
        "<tt>backend/</tt> &mdash; FastAPI app (<tt>main.py</tt>), routers, services (S3, Spark, EMR, BigQuery), "
        "<tt>jobs/spark_aggregate_job.py</tt>, SQLAlchemy models, tests.",
        "<tt>frontend/</tt> &mdash; Vite React SPA: pages (Dashboard, Upload, Pipeline, Results, Login, SystemHealth), "
        "components (charts, uploader, pipeline status), contexts (Auth, Theme, Pipeline).",
        "<tt>docker-compose.yml</tt> &mdash; MinIO, backend, frontend orchestration.",
        "<tt>render.yaml</tt> &mdash; optional cloud deployment blueprint.",
        "<tt>docs/</tt> &mdash; SRS and generated project report PDF.",
    ]
    for line in layout_lines:
        story.append(_p(line, s["body"]))

    story.append(Spacer(1, 20))
    story.append(_p("&mdash; End of report &mdash;", s["meta"]))

    return story


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    body_font, bold_font = _register_fonts()
    styles = _styles(body_font, bold_font)

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="AutoStream Project Report",
        author="Project Team / Course Submission",
    )
    doc.build(build_story(styles))
    print(f"Wrote: {OUT_PDF}")


if __name__ == "__main__":
    main()
