# AutoStream — Distributed Data Processing Pipeline

**Full Project Report**

| Field | Detail |
|--------|--------|
| **Project name** | AutoStream (Distributed Pipeline Application) |
| **Course** | DSC3219 — Cloud and Distributed Computing |
| **Document type** | Full technical / project report |
| **Version** | 1.0 |
| **Date** | April 2026 |

---

## Document control

| Item | Detail |
|------|--------|
| **Intended audience** | Course assessors, technical reviewers, maintainers |
| **Related documents** | `docs/MILESTONE_01_SRS.md`, `README.md`, `backend/.env.example`, `frontend/.env.example` |
| **Figures** | Screenshots are inserted at numbered placeholders (Figure S1–S8). Replace each placeholder with your own capture before final submission. |

---

## Table of contents

1. [Executive summary](#1-executive-summary)  
2. [Introduction](#2-introduction)  
3. [Scope and objectives](#3-scope-and-objectives)  
4. [System architecture](#4-system-architecture)  
5. [Technology stack](#5-technology-stack)  
6. [Functional description](#6-functional-description)  
7. [Data processing and pipeline execution](#7-data-processing-and-pipeline-execution)  
8. [Results and analytics storage](#8-results-and-analytics-storage)  
9. [Non-functional requirements](#9-non-functional-requirements)  
10. [Security and configuration](#10-security-and-configuration)  
11. [Deployment](#11-deployment)  
12. [Testing and validation](#12-testing-and-validation)  
13. [Challenges and resolutions](#13-challenges-and-resolutions)  
14. [Future work](#14-future-work)  
15. [Conclusion](#15-conclusion)  
16. [References](#16-references)  
17. [Appendices](#appendices)

---

## 1. Executive summary

AutoStream is a web-based **pipeline console** that demonstrates core cloud and distributed computing patterns: **ingestion** of datasets into **S3-compatible object storage** (MinIO or AWS S3), **parallel batch processing** with **Apache Spark** (local subprocess or optional **AWS EMR**), and **persistence of aggregated outputs** in **Google BigQuery** for analytical querying and dashboard visualization. A **React** single-page application provides authentication, file upload, pipeline control, **live job status** (including **Server-Sent Events**), and results views (charts, tables, export). The **FastAPI** backend exposes REST APIs, **JWT**-based authentication, rate limiting, and health endpoints.

This report consolidates **requirements alignment** (Milestone SRS), **architecture**, **implementation highlights**, **deployment options**, and **validation** for assessors and maintainers.

---

## 2. Introduction

### 2.1 Purpose

The project answers the need for a **reproducible, end-to-end demonstration** of:

- **Distributed object storage** for raw data landing;
- **Parallel batch computation** (MapReduce-style aggregation via Spark);
- **Analytical warehouse** integration for downstream SQL and reporting.

The baseline **Software Requirements Specification** (`docs/MILESTONE_01_SRS.md`) defines functional and non-functional requirements; this report describes how the implementation satisfies them and documents constraints relevant to coursework and demonstration environments.

### 2.2 Product perspective

AutoStream is described in the SRS as a **three-tier** system:

- **Client:** single-page application (React) — dashboard, upload, pipeline, results.
- **Server:** FastAPI — authentication, orchestration, integration with storage and warehouse.
- **Infrastructure:** S3-compatible storage + analytical warehouse (BigQuery), optionally **containerized** (Docker Compose) for local or cloud-like deployment.

---

### Screenshot placeholder — Figure S1 (optional cover or title slide asset)

> **Figure S1 — Project branding / landing (optional)**  
> *Replace with:* Application logo, login page hero, or dashboard overview suitable for a cover or opening slide.

![Figure S1 — Placeholder: project branding or landing screen](figures/PLACEHOLDER_S1_branding_or_landing.png)

*Caption: Optional visual identity or primary UI entry point.*

---

## 3. Scope and objectives

### 3.1 In scope

- Web-based **pipeline console** for **authenticated** users.
- **Input stage:** ingest datasets into **S3-compatible** storage (e.g. MinIO, AWS S3).
- **Processing stage:** **batch** jobs (e.g. aggregate, filter, wordcount-style) via **PySpark**; optional dispatch to **EMR**.
- **Result stage:** **summary metrics** and **per-group detail rows** in **BigQuery** (when enabled); API and UI for summary, pagination, and export.
- **Operational visibility:** health checks for storage and warehouse.
- **Security:** application-level authentication and authorization for sensitive operations.

### 3.2 Out of scope (current release)

- Primary **real-time streaming** path (Kafka/Kinesis) as the main ingestion mechanism.
- Multi-tenant **billing**, chargeback, or SLA-backed production operations.
- Replacement of institution-wide **IAM**; the system documents **application-level** security and integration points for cloud IAM.

### 3.3 System goals (SRS)

| ID | Goal |
|----|------|
| G-1 | Single console: upload → storage → processing → results. |
| G-2 | Demonstrate **distributed storage** and **parallel batch processing** (MapReduce-style patterns). |
| G-3 | Persist aggregates in a **managed analytical warehouse** (BigQuery). |
| G-4 | **Authenticated** access to uploads, jobs, and results. |
| G-5 | **Deployable** via container composition for repeatable demos. |

---

## 4. System architecture

### 4.1 Logical architecture

The system separates **presentation**, **API/orchestration**, **object storage**, **compute** (Spark), and **analytical persistence** (BigQuery). The backend records **pipeline job state** in a relational store (SQLAlchemy), streams coarse **stage lines** from the worker process, and serves results from the configured **results backend**.

### Screenshot placeholder — Figure S2 (architecture diagram)

> **Figure S2 — High-level architecture**  
> *Replace with:* Your architecture diagram (client → API → MinIO/S3 → Spark → BigQuery). You may export from draw.io, PowerPoint, or reuse a figure from your PDF report generator.

![Figure S2 — Placeholder: high-level architecture diagram](figures/PLACEHOLDER_S2_architecture.png)

*Caption: Client tier, API tier, storage tier, compute tier, and warehouse.*

### 4.2 Primary request flow

1. User **authenticates** → receives **JWT**.  
2. User **uploads** a file → object stored under configured **raw prefix**.  
3. User **starts a job** referencing the object key and column mapping.  
4. **Spark** (or Python fallback for bounded inputs) processes data; stages update job record / SSE.  
5. On success, **results** are written to BigQuery (or SQLite path in offline configurations); UI shows **summary and detail**.

---

## 5. Technology stack

| Layer | Technologies |
|-------|----------------|
| Frontend | React (Vite), React Router, charts (e.g. Recharts), Tailwind-style styling |
| API | FastAPI, Pydantic, Uvicorn |
| Auth | JWT (e.g. python-jose), passlib/bcrypt |
| Rate limiting | SlowAPI |
| Object storage | boto3; **MinIO** or **AWS S3** (S3 API) |
| Processing | **PySpark**; optional **AWS EMR** (`spark-submit`) |
| Warehouse | **Google BigQuery** (`google-cloud-bigquery`) |
| App persistence | SQLAlchemy 2.x async; SQLite / Postgres via `DATABASE_URL` |
| Deployment | Docker, Docker Compose; optional Render blueprint (`render.yaml`) |

---

## 6. Functional description

### 6.1 Authentication (`/api/auth`)

Registration and login issue **signed JWTs**; protected routes require a valid `Authorization: Bearer` header. Passwords are stored using **strong one-way hashing**.

### Screenshot placeholder — Figure S3 (Login / Register)

> **Figure S3 — Authentication UI**  
> *Replace with:* Login and Register tabs, email/password fields, Sign in / Register button, theme toggle if applicable.

![Figure S3 — Placeholder: login and register screen](figures/PLACEHOLDER_S3_auth_login_register.png)

*Caption: Application-level authentication entry point.*

### 6.2 Upload (`/api/upload`)

Authenticated users upload **CSV / JSON / Parquet** (per validation rules) to the configured bucket under a **raw prefix**. Listing and optional deletion support pipeline input management.

### Screenshot placeholder — Figure S4 (Upload)

> **Figure S4 — Dataset upload**  
> *Replace with:* Upload page showing file picker, upload button, and list of objects (or success message).

![Figure S4 — Placeholder: upload page with file list](figures/PLACEHOLDER_S4_upload.png)

*Caption: Ingest stage: raw data landing in object storage or local fallback.*

### 6.3 Pipeline (`/api/pipeline`)

Users start jobs with **object key**, **job type**, and **group / value columns** where applicable. The API validates presence of the object when storage is reachable, creates a **pipeline job** record, and schedules processing. **Status**, **history**, **SSE** stream, and **stop** support the UI.

### Screenshot placeholder — Figure S5 (Pipeline run and status)

> **Figure S5 — Pipeline execution**  
> *Replace with:* Pipeline page showing job parameters, Start/Run control, and live status or stage updates (SSE).

![Figure S5 — Placeholder: pipeline page with live status](figures/PLACEHOLDER_S5_pipeline.png)

*Caption: Processing stage orchestration and observability.*

### 6.4 Results (`/api/results`)

Completed jobs expose **summary metrics**, chart-oriented series, **paginated** detail rows, and **CSV export** where implemented. Errors are explicit when jobs are incomplete or reads fail.

### Screenshot placeholder — Figure S6 (Results dashboard)

> **Figure S6 — Results and visualization**  
> *Replace with:* Results page with charts, KPIs or summary cards, and data table (pagination visible).

![Figure S6 — Placeholder: results dashboard](figures/PLACEHOLDER_S6_results.png)

*Caption: Result stage: analytics presentation and export.*

### 6.5 Health (`/api/health`)

System health reports **connectivity** for storage and warehouse to support operations and demos.

### Screenshot placeholder — Figure S7 (System health)

> **Figure S7 — System health**  
> *Replace with:* Health page or JSON snippet from `/api/health/system` showing storage and warehouse status.

![Figure S7 — Placeholder: system health](figures/PLACEHOLDER_S7_health.png)

*Caption: Operational visibility for storage and warehouse backends.*

---

## 7. Data processing and pipeline execution

The worker script (`backend/jobs/spark_aggregate_job.py`) implements a **batch** path: read input (S3 download or local path when applicable), optionally use **Spark** for partitioned read and grouped aggregation, emit **stage markers** for the API to consume, and write outputs via the configured **results backend**.

Supported modes include:

- **Local subprocess** with `SPARK_MASTER` (e.g. `local[*]`) for coursework-scale datasets.  
- **EMR** mode: `spark-submit` on a cluster with script URI and polling (when configured).  
- **Fallback:** bounded **Python** aggregation when Spark is unavailable (demonstrability constraint).

### Screenshot placeholder — Figure S8 (Spark / terminal / logs — optional)

> **Figure S8 — Processing evidence (optional)**  
> *Replace with:* Spark UI / driver logs snippet, backend log lines showing `PIPELINE_STAGE`, or EMR step status screenshot.

![Figure S8 — Placeholder: Spark or job logs evidence](figures/PLACEHOLDER_S8_spark_or_logs.png)

*Caption: Evidence of distributed batch execution (optional for oral defense).*

---

## 8. Results and analytics storage

**BigQuery (primary):** On startup, the API may ensure **dataset and tables** (configurable names). Completed jobs insert **summary** and **detail** rows suitable for SQL analytics and dashboard consumption.

**SQLite (optional):** Some configurations support a **local SQLite** results path for offline development (`RESULTS_BACKEND` / related settings).

**BigQuery constraints:** Usage may be subject to GCP billing and free-tier policies; deployments must use a supported write strategy (documented in ops notes).

---

## 9. Non-functional requirements

Aligned with the SRS:

| Theme | Examples (SRS IDs) |
|--------|---------------------|
| Security | NFR-SEC-01–05: hashed passwords, JWT secret externalized, credentials via env, security headers, CORS |
| Usability | NFR-USE-01–03: coherent navigation, surfaced errors, theme preference |
| Reliability | NFR-REL-01–03: terminal job states, SSE behavior, Spark fallback |
| Performance | NFR-PERF-01–03: rate limits, capped page sizes |
| Maintainability | NFR-MAIN-01–02: externalized configuration, containerization |

---

## 10. Security and configuration

- **Secrets** (JWT `SECRET_KEY`, cloud keys, service account JSON paths) belong in **environment variables** or secret managers — not in public repositories.  
- **`.env` patterns:** use `backend/.env.example` and `frontend/.env.example` as templates.  
- **Production:** HTTPS, strict CORS, and hardened `SECRET_KEY` are recommended.  
- **S3 / MinIO:** path-style addressing and explicit endpoint URLs are common for MinIO (`S3_ENDPOINT_URL`, `S3_FORCE_PATH_STYLE`).

---

## 11. Deployment

### 11.1 Local development

- **Docker Compose:** brings up **MinIO** (ports 9000/9001), optional built **backend** and **frontend** services per `docker-compose.yml`.  
- **Hybrid dev:** run FastAPI from `backend/` and Vite from `frontend/`; Vite **proxies** `/api` to the backend in development.

### Screenshot placeholder — Figure S9 (Docker / services)

> **Figure S9 — Deployment / runtime**  
> *Replace with:* Docker Desktop showing `minio` / `backend` / `frontend` containers running, or cloud dashboard (e.g. Render) if deployed.

![Figure S9 — Placeholder: Docker or cloud deployment view](figures/PLACEHOLDER_S9_deployment.png)

*Caption: Reproducible environment for demo and assessment.*

### 11.2 Cloud-shaped deployment

`render.yaml` illustrates **containerized** web services with health check path `/api/health/system`. Environment secrets are set in the hosting dashboard.

---

## 12. Testing and validation

- **Automated:** `pytest` suite exercises HTTP API flows (auth, pipeline scheduling with appropriate mocks). Run from `backend/`:  
  `pytest tests/ -v`  
- **Manual / demo:** SRS validation table maps **requirement IDs** to **demo steps** (register → upload → run → results → export).  
- **Smoke:** End-to-end scripts or manual checks against a running API verify **health**, **upload**, and **job completion**.

---

## 13. Challenges and resolutions

Typical issues in integrated cloud coursework projects include:

| Challenge | Mitigation |
|-----------|------------|
| **AWS credentials in Spark subprocess** | Pass credentials via merged environment; avoid empty env overrides; load `backend/.env` with stable path; optional `PIPELINE_LOCAL_FILE` when using disk fallback |
| **MinIO vs AWS** | Single S3 API abstraction; path-style + endpoint for MinIO |
| **BigQuery setup** | Service account JSON path; dataset/tables bootstrap with clear warnings on misconfiguration |
| **PySpark availability** | Document `pip install pyspark` for local runs; fallback path for bounded data |

---

## 14. Future work

- Primary **streaming** ingestion (Kafka/Kinesis) as an extended track.  
- Richer **observability** (metrics, structured logging, tracing).  
- **CI/CD** with automated tests against Compose stacks.  
- Additional **job types** and stricter **multi-tenant** controls for production scenarios.

---

## 15. Conclusion

AutoStream provides a **coherent story** aligned with cloud and distributed computing learning outcomes: **S3-compatible landing zone**, **Spark-based batch processing** with optional **EMR** scale-out, and **warehouse-backed** analytical outputs with a modern **API** and **UI**. Requirements, architecture, and validation are **traceable** to the SRS and suitable for coursework assessment.

---

## 16. References

1. Course: DSC3219 *Cloud and Distributed Computing* — project-based assessment (Easter 2026).  
2. Project repository: `README.md`, `docs/MILESTONE_01_SRS.md`, configuration templates.  
3. Google Cloud. *BigQuery documentation.* https://cloud.google.com/bigquery/docs  
4. MinIO Project. *MinIO Object Storage documentation.* https://min.io/docs/  
5. FastAPI. *Documentation.* https://fastapi.tiangolo.com/  
6. Apache Spark. *Documentation.* https://spark.apache.org/docs/latest/  

*(Expand with full IEEE or APA bibliography as required by your instructor.)*

---

## Appendices

### Appendix A — SRS requirement traceability (summary)

| Area | SRS IDs | Coverage |
|------|---------|----------|
| Auth | FR-AUTH-01–04 | Register, login, JWT, protected routes |
| Storage | FR-IN-01–04 | Upload, list, delete, validation |
| Pipeline | FR-PROC-01–07 | Run, verify object, worker, status, history, SSE, stop |
| Results | FR-RES-01–05 | Warehouse writes, summary, pagination, CSV, errors |
| Ops | FR-OPS-01–02 | Health, rate limiting |

### Appendix B — Screenshot checklist (for final PDF)

Before exporting the final PDF report:

- [ ] **S1** — Branding / landing (optional)  
- [ ] **S2** — Architecture diagram  
- [ ] **S3** — Login / Register  
- [ ] **S4** — Upload  
- [ ] **S5** — Pipeline + status  
- [ ] **S6** — Results (charts + table)  
- [ ] **S7** — System health  
- [ ] **S8** — Spark/logs (optional)  
- [ ] **S9** — Docker or cloud deployment  

**Tip:** Save images under `docs/figures/` using the filenames referenced above, or update the image paths in this file to match your folder structure.

### Appendix C — API surface (summary)

| Prefix | Purpose |
|--------|---------|
| `/api/auth` | Register, login, current user |
| `/api/upload` | Multipart upload, list, delete |
| `/api/pipeline` | Run job, status, history, SSE, stop |
| `/api/results` | Summary, detail pages, CSV export |
| `/api/health` | System / storage / diagnostics |
| `/docs` | OpenAPI (when server runs) |

---

*End of report (Markdown source). Convert to PDF using your institution’s font and spacing rules if required (e.g. Trebuchet MS, 12 pt, 1.5 line spacing, justified).*
