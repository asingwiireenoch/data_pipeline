"""One-off: print row counts for pipeline result tables in BigQuery."""
from config import get_settings
from services import bigquery_service

s = get_settings()
c = bigquery_service._get_bq_client()
p = c.project
for name in (s.bq_summary_table, s.bq_detail_table):
    fq = f"`{p}.{s.bq_dataset}.{name}`"
    q = f"SELECT COUNT(1) AS c FROM {fq}"
    n = list(c.query(q).result())[0]["c"]
    print(f"{name}: {int(n)}")
