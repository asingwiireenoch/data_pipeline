# Distributed Pipeline Application

A full-stack, distributed pipeline architecture demonstrating:
- **FastAPI / React** monolithic management interface.
- **Spark** (Local or AWS EMR) for map-reduce transformations.
- **MinIO (S3-compatible)** for raw data landing (AWS S3 supported too).
- **Local SQLite** for aggregated results serving (free/open source default).

## Core Flow
1. User uploads a CSV/JSON/Parquet dataset via the React UI, which lands in **MinIO/S3**.
2. User triggers a pipeline job. The FastAPI backend dispatches a **PySpark** job.
3. The PySpark job executes a MapReduce-style aggregation (e.g. grouped by column, mapping sum/counts, reducing to averages) over the S3 data.
4. The processing stage writes final grouped metrics into local **SQLite** tables (summary and detail).
5. The React UI displays progress in real-time using **Server-Sent Events (SSE)**.
6. The user views interactive charts and paginated results queried from **SQLite**.

---

## 🚀 Setup & Local Development

### 1. Prerequisites
- Docker & Docker Compose
- Python 3.10+ (for local backend development)
- Node 18+ (for local frontend development)

### 2. MinIO / Local Configuration
No paid cloud credentials are required for default local development.
- **MinIO (default local):** started automatically by Docker Compose on ports `9000` (API) and `9001` (console).
- **AWS (optional instead of MinIO):** IAM User/Role with `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`, `s3:ListBucket`. (If using EMR, see EMR Setup below).

### 3. Environment Variables
1. **Backend:** Copy `backend/.env.example` to `backend/.env`.
   Fill in MinIO/S3 settings. Results are stored locally in SQLite by default.
2. **Frontend:** Copy `frontend/.env.example` to `frontend/.env`.
   Set `VITE_API_URL=http://localhost:8000` for local dev.

### 4. Running with Docker Compose
```bash
docker compose up --build
```
- Frontend: http://localhost:8080
- Backend API Docs: http://localhost:8000/docs
- MinIO API: http://localhost:9000
- MinIO Console: http://localhost:9001 (user/pass: `minioadmin` / `minioadmin`)

### 5. Running Locally (Without Docker)

**Backend:**
```bash
cd backend
python -m venv .venv

# On Mac/Linux:
source .venv/bin/activate

# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Or Windows (Command Prompt):
# .venv\Scripts\activate.bat

pip install -r requirements.txt
pip install pyspark  # Required to run Spark jobs locally
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## ⚡ EMR Setup (Distributed Spark)

By default, the backend runs Spark locally via a subprocess. To dispatch to a real cluster:

1. Launch an AWS EMR Cluster (emr-6.x or 7.x, Spark 3.x installed).
2. Upload `backend/jobs/spark_aggregate_job.py` to your S3 bucket.
3. Update your `backend/.env`:
   - `SPARK_BACKEND=emr`
   - `EMR_CLUSTER_ID=j-XXXXXXXXXXX`
   - `EMR_SPARK_SCRIPT_S3_URI=s3://your-bucket/.../spark_aggregate_job.py`
4. The EMR master node needs the `google-cloud-bigquery` library installed and the GCP Service Account JSON placed on it. Add a bootstrap action to the cluster or SSH into the master node manually.

---

## 🧪 Testing

The backend includes a `pytest` suite for the HTTP API (auth, upload, pipeline dispatch). PySpark logic runs out-of-process and is functionally tested end-to-end via the UI.

```bash
cd backend
pip install pytest pytest-asyncio httpx
pytest tests/ -v
```
