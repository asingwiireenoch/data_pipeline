# Software Requirements Specification (SRS)

**Project name:** AutoStream (Distributed Data Processing Pipeline)  
**Course:** DSC3219 — Cloud and Distributed Computing  
**Document:** Milestone One — Requirements Specification & Planning  
**Version:** 1.0  
**Date:** April 2026  

---

## Document control

| Item | Detail |
|------|--------|
| Intended audience | Course assessors, developers, maintainers |
| Related standards | IEEE-style structure for requirements; course Moodle submission rules apply |
| Format note for submission | For final PDF: set body font to **Trebuchet MS**, **12 pt**, **1.5 line spacing**, **justified** alignment, per examination instructions |

---

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) defines what the **AutoStream** system must do, its **functional** and **non-functional** requirements, **goals**, **scope**, **constraints**, and **validation criteria**. It is the baseline for design (Milestone Two), implementation (Milestone Three), and acceptance testing.

### 1.2 Scope

**In scope**

- A web-based **pipeline console** for authenticated users.
- **Input stage:** ingest user datasets into **distributed object storage** (S3-compatible; e.g. MinIO or AWS S3).
- **Processing stage:** run **batch aggregation** (and related job types) over stored objects using a **parallel processing** stack (Apache Spark where available, with a controlled fallback).
- **Result stage:** persist **aggregated metrics and detail rows** in a **cloud data warehouse** (Google BigQuery), and expose results through the API and UI.
- **Operational visibility:** health checks for storage and warehouse connectivity.
- **Security:** user **authentication** and **authorization** for all sensitive operations.

**Out of scope (current release)**

- Real-time streaming ingestion (Kafka/Kinesis) as a primary path.
- Multi-tenant billing, chargeback, or SLA-backed production operations.
- Replacement of institution-wide IAM; the system documents **application-level** security and integration points for cloud IAM.

### 1.3 Definitions and acronyms

| Term | Meaning |
|------|---------|
| SRS | Software Requirements Specification |
| API | Application Programming Interface (REST, JSON) |
| JWT | JSON Web Token used for stateless session authentication |
| S3 | Amazon Simple Storage Service API; **S3-compatible** stores (e.g. MinIO) use the same API |
| SSE | Server-Sent Events for job status streaming |
| BQ | Google BigQuery (analytical data warehouse) |

### 1.4 References

1. Course examination paper: *DSC3219 Cloud and Distributed Computing — Project-based assessment* (Easter 2026).  
2. Project repository documentation: `README.md`, configuration templates (`backend/.env.example`).  
3. Google Cloud. *BigQuery documentation.* https://cloud.google.com/bigquery/docs  
4. MinIO Project. *MinIO Object Storage documentation.* https://min.io/docs/  

*(Expand with full IEEE-formatted entries in the final report bibliography.)*

---

## 2. Overall description

### 2.1 Product perspective

AutoStream is a **three-tier** style system:

- **Client:** Single Page Application (React) — dashboard, upload, pipeline control, results.
- **Server:** FastAPI backend — authentication, orchestration, integration with storage and warehouse.
- **Infrastructure:** Object storage (S3-compatible) + analytical warehouse (BigQuery), optionally containerized (e.g. Docker Compose) for local or cloud deployment.

### 2.2 User classes

| User class | Description |
|------------|-------------|
| Registered analyst | Authenticated user who uploads files, runs jobs, views results. |
| System administrator | Configures environment variables, credentials, buckets, BigQuery dataset; monitors health. |

### 2.3 Operating environment

- **Client:** Modern web browser (Chrome, Edge, Firefox — recent versions).
- **Server:** Python 3.12+ runtime; optional container runtime for deployment.
- **Network:** HTTPS recommended in production; CORS configured for known frontend origins.

### 2.4 Design and implementation constraints

- Warehouse writes must respect **BigQuery** project/dataset/table configuration and **credential** model (service account or equivalent).
- Object storage must support **S3 API** semantics used by the backend (including optional **path-style** and **custom endpoint** for MinIO).
- Processing jobs must remain **bounded** for typical coursework datasets (driver-side aggregation after group-by for moderate cardinality).

---

## 3. System goals

| ID | Goal |
|----|------|
| G-1 | Provide a **single console** to move data from upload → storage → processing → warehouse-backed results. |
| G-2 | Demonstrate **distributed storage** and **parallel batch processing** aligned with MapReduce-style aggregation patterns. |
| G-3 | Persist **aggregated outputs** in a **managed analytical warehouse** (BigQuery) for SQL analytics. |
| G-4 | Enforce **authenticated access** to uploads, jobs, and results. |
| G-5 | Remain **deployable** via container composition for repeatable demos and assessment. |

---

## 4. Functional requirements

Functional requirements describe **what the system shall do**.

### 4.1 User account and session

| ID | Requirement |
|----|-------------|
| FR-AUTH-01 | The system **shall** allow a user to **register** with an email and password. |
| FR-AUTH-02 | The system **shall** allow a registered user to **log in** and receive a **JWT** for subsequent API calls. |
| FR-AUTH-03 | The system **shall** allow an authenticated user to **retrieve profile** information (`/me`). |
| FR-AUTH-04 | The system **shall** **reject** unauthenticated access to protected endpoints (upload, pipeline, results) with **401 Unauthorized**. |

### 4.2 Input stage — distributed storage

| ID | Requirement |
|----|-------------|
| FR-IN-01 | The system **shall** allow an authenticated user to **upload** a data file to the **raw object namespace** (S3-compatible bucket under a configured prefix). |
| FR-IN-02 | The system **shall** **list** objects available for pipeline input. |
| FR-IN-03 | The system **shall** support **deletion** of an uploaded object when requested by an authenticated user (where configured). |
| FR-IN-04 | The system **shall** validate **filename** and **size** constraints before accepting uploads. |

### 4.3 Processing stage — pipeline execution

| ID | Requirement |
|----|-------------|
| FR-PROC-01 | The system **shall** allow an authenticated user to **start a pipeline job** referencing a stored object key, **job type** (e.g. aggregate, filter, wordcount), **group column**, and **value column** (where applicable). |
| FR-PROC-02 | The system **shall** **verify** that the input object exists in storage before scheduling the job (when storage is reachable). |
| FR-PROC-03 | The system **shall** execute processing via a **batch worker** (subprocess Spark script or equivalent path) and update **job status** and **stage** information. |
| FR-PROC-04 | The system **shall** expose **job status** by job identifier for the owning user. |
| FR-PROC-05 | The system **shall** expose a **history** of the user’s recent jobs. |
| FR-PROC-06 | The system **shall** support **Server-Sent Events (SSE)** streaming of job status for live UI updates. |
| FR-PROC-07 | The system **shall** allow the user to **request stop** of a running job where technically supported. |

### 4.4 Result stage — data warehouse and presentation

| ID | Requirement |
|----|-------------|
| FR-RES-01 | Upon successful completion, the system **shall** persist **summary metrics** and **per-group detail rows** for the job in the configured **results backend** (BigQuery warehouse when enabled). |
| FR-RES-02 | The system **shall** provide a **summary** view (metrics and chart-oriented series) for a **completed** job belonging to the user. |
| FR-RES-03 | The system **shall** provide a **paginated table** of detail rows for a completed job. |
| FR-RES-04 | The system **shall** support **CSV export** of detail rows for a completed job. |
| FR-RES-05 | The system **shall** return **clear errors** if the job is not completed or if the warehouse read fails. |

### 4.5 Operations and monitoring

| ID | Requirement |
|----|-------------|
| FR-OPS-01 | The system **shall** expose a **system health** endpoint reporting storage and warehouse checks. |
| FR-OPS-02 | The system **shall** expose **rate limiting** on sensitive endpoints to mitigate abuse (configurable limits). |

---

## 5. Non-functional requirements

Non-functional requirements specify **quality attributes**: security, usability, reliability, performance, maintainability.

### 5.1 Security

| ID | Requirement |
|----|-------------|
| NFR-SEC-01 | Passwords **shall** be stored using a **strong one-way hashing** algorithm (not plaintext). |
| NFR-SEC-02 | API authentication **shall** use **signed JWTs** with a configurable **secret key** (not committed in plaintext to public repositories). |
| NFR-SEC-03 | Object storage and warehouse credentials **shall** be supplied via **environment variables** or secret injection, not hard-coded in source. |
| NFR-SEC-04 | The API **shall** send **security headers** (e.g. `X-Content-Type-Options`, `X-Frame-Options`) on HTTP responses. |
| NFR-SEC-05 | CORS **shall** be restricted to **explicit origins** in production configurations. |

### 5.2 Usability

| ID | Requirement |
|----|-------------|
| NFR-USE-01 | The web UI **shall** provide a coherent **navigation** structure (e.g. dashboard, upload, pipeline, results). |
| NFR-USE-02 | The UI **shall** surface **job status** and **actionable error messages** during upload and pipeline execution. |
| NFR-USE-03 | The UI **shall** support **light and dark** themes with persistent preference where implemented. |

### 5.3 Reliability and availability

| ID | Requirement |
|----|-------------|
| NFR-REL-01 | Job execution **shall** record **terminal states** (e.g. completed, failed, stopped) and retain **error messages** for failed runs. |
| NFR-REL-02 | Client streaming **shall** tolerate transient disconnects without falsely treating completed jobs as fatal errors (graceful SSE behavior). |
| NFR-REL-03 | The processing path **shall** provide a **fallback processing mode** when the Spark runtime is unavailable (bounded datasets), to preserve demonstrability. |

### 5.4 Performance (constraints)

| ID | Requirement |
|----|-------------|
| NFR-PERF-01 | Upload and pipeline endpoints **shall** enforce configurable **rate limits** to protect the service. |
| NFR-PERF-02 | Result queries **shall** cap **page size** to a maximum (e.g. 200 rows per page) to avoid excessive memory use. |
| NFR-PERF-03 | Typical coursework-scale files (up to configured upload limit) **shall** complete processing within **reasonable interactive demo** time on provided hardware profiles. |

### 5.5 Maintainability and portability

| ID | Requirement |
|----|-------------|
| NFR-MAIN-01 | Configuration **shall** be externalized (e.g. `.env`) with an **example template** for setup. |
| NFR-MAIN-02 | The backend **shall** be containerizable with declared dependencies (`requirements.txt`, Docker). |

---

## 6. System constraints

| ID | Constraint |
|----|------------|
| C-ENV-01 | BigQuery usage **may** be constrained by **GCP billing / free tier** policies (e.g. DML vs load jobs); deployment **must** use a supported write strategy. |
| C-ENV-02 | S3-compatible endpoints **may** require **path-style** addressing and explicit **endpoint URL** (e.g. MinIO). |
| C-LEGAL-01 | User datasets **must** comply with academic integrity and data-use policies; the system does not provide legal compliance automation. |

---

## 7. Validation criteria (acceptance)

Validation criteria define how Milestone One requirements are **verified** (traceability for testing and demo).

| Req ID | Validation method | Pass criterion |
|--------|-------------------|----------------|
| FR-AUTH-01–04 | Test / demo | User can register, login, access protected routes only with valid JWT; 401 without token. |
| FR-IN-01–04 | Test / demo | File uploads appear in listing; invalid files rejected with clear message. |
| FR-PROC-01–07 | Test / demo | Job runs end-to-end; status updates visible; history lists jobs; SSE receives updates. |
| FR-RES-01–05 | Test / demo | Completed job shows metrics and table; CSV downloads; incomplete job returns documented error. |
| NFR-SEC-01–05 | Inspection / config review | Hashed passwords; JWT secret externalized; security headers present; CORS documented. |
| NFR-USE-01–03 | Demo walkthrough | Reviewers can complete upload → run → results without dead ends. |
| NFR-REL-01–03 | Test | Failed jobs show errors; SSE behavior acceptable on completion; fallback path works when Spark absent. |

---

## 8. Traceability summary

- **Functional coverage:** Authentication, storage I/O, pipeline orchestration, warehouse-backed results, monitoring.  
- **Non-functional coverage:** Security, usability, reliability, performance bounds, maintainability.  
- **Out-of-scope items** are explicit to avoid scope creep before Milestone Two.

---

## 9. Sign-off (optional for coursework)

| Role | Name | Signature / Date |
|------|------|-------------------|
| Author | | |
| Reviewer | | |

---

*End of Milestone One SRS (draft suitable for conversion to course PDF format).*
