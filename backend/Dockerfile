# API only (no JVM). Use SPARK_BACKEND=emr in production, or mount PySpark locally for subprocess mode.
FROM python:3.12-slim-bookworm

WORKDIR /app
RUN mkdir -p /app/data

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

# Railway/Render set PORT; default 8000 for docker-compose
CMD sh -c 'uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}'
