"""BigQuery execution wrapper.

Single ``run_query()`` entrypoint applied AFTER ``sql_validator.validate_sql``.
Adds a hard timeout and a safety byte cap so a runaway query can't blow budgets.
Returns a structured result dict (never raises — errors become a string field).
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from google.api_core.exceptions import GoogleAPICallError
from google.cloud import bigquery

from src.config import settings


MAX_BYTES_BILLED = 1_000_000_000  # 1 GB ceiling per query — belt-and-suspenders


@lru_cache(maxsize=1)
def _client() -> bigquery.Client:
    return bigquery.Client(project=settings.gcp_project, location=settings.bq_location)


def run_query(
    sql: str,
    timeout_s: int | None = None,
    max_results: int | None = None,
) -> dict[str, Any]:
    """Execute a validated SELECT and return a serializable result dict.

    Keys returned:
      - rows: list[dict] of records (each row as a column->value dict)
      - row_count: int
      - columns: list[str]
      - bytes_processed: int
      - error: str (only present on failure)
    """
    timeout_s = timeout_s if timeout_s is not None else settings.sql_timeout_s
    max_results = max_results if max_results is not None else settings.sql_default_row_limit

    job_config = bigquery.QueryJobConfig(
        use_query_cache=True,
        maximum_bytes_billed=MAX_BYTES_BILLED,
    )

    try:
        client = _client()
        job = client.query(sql, job_config=job_config)
        df = job.result(timeout=timeout_s).to_dataframe()
        if max_results is not None and len(df) > max_results:
            df = df.head(max_results)
    except GoogleAPICallError as exc:
        return {"error": f"BigQuery error: {exc.message}", "rows": [], "row_count": 0, "columns": []}
    except TimeoutError as exc:
        return {"error": f"BigQuery query timed out after {timeout_s}s: {exc}", "rows": [], "row_count": 0, "columns": []}
    except Exception as exc:  # noqa: BLE001 — surface any unexpected error gracefully
        return {"error": f"BigQuery execution failed: {exc}", "rows": [], "row_count": 0, "columns": []}

    # Convert dataframe to serializable records. dates → ISO strings.
    records: list[dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        records.append({k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()})
    return {
        "rows": records,
        "row_count": len(records),
        "columns": list(df.columns),
        "bytes_processed": int(job.total_bytes_processed or 0),
    }


__all__ = ["run_query"]
