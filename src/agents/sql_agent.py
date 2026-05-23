"""SQL agent — NLQ → validated BigQuery SQL → execute → summarize.

Pipeline:
  1. Gemini 2.5 Pro generates SQL grounded in the schema (NLQ → SQL).
  2. ``sql_validator.validate_sql`` enforces SELECT-only + allow-list + LIMIT.
  3. ``bigquery_client.run_query`` executes with timeout + byte cap.
  4. Gemini 2.5 Flash writes a two-sentence NL summary of the rows.

Returns a ``SQLResult``-shaped dict. On failure, the ``error`` field is set
to a user-facing string and ``rows`` is empty.
"""
from __future__ import annotations

from langchain_google_vertexai import ChatVertexAI
from pydantic import BaseModel, Field

from src.config import (
    GEMINI_FLASH_MODEL,
    GEMINI_PRO_MODEL,
    fully_qualified,
    settings,
)
from src.observability import observe
from src.state import SQLResult
from src.tools.bigquery_client import run_query
from src.tools.sql_validator import validate_sql

SCHEMA_DOC = f"""You have access to ONE BigQuery dataset:
  project: {settings.gcp_project}
  dataset: {settings.bq_dataset}
  location: {settings.bq_location}

Tables (use the fully-qualified name `project.dataset.table` in FROM clauses):

1) {fully_qualified("orders")}  -- 500 rows of order transactions
   - order_id          STRING   PK like 'ORD-0001'..'ORD-0500'
   - supplier_id       STRING   FK -> suppliers
   - product_name      STRING   one of 25 medical supplies
   - category          STRING   PPE | Pharma | Equipment | Consumables
   - quantity          INT64    units ordered (10..1000)
   - unit_price        FLOAT64  USD
   - order_date        DATE     2025-07-01..2026-04-30
   - delivery_date     DATE     NULL if pending/cancelled
   - status            STRING   pending | shipped | delivered | cancelled
   - warehouse_region  STRING   US-East | US-West | US-Central | EU-West

2) {fully_qualified("suppliers")}  -- 20 rows
   - supplier_id           STRING   PK 'SUP-001'..'SUP-020'
   - supplier_name         STRING
   - country               STRING   USA | Germany | India | China | Japan | UK
   - compliance_tier       STRING   'Tier-1 (FDA-approved)' | 'Tier-2 (audit-pending)' | 'Tier-3 (new)'
   - avg_lead_time_days    INT64    3..45
   - defect_rate_pct       FLOAT64  0.1..12.0
   - contract_expiry       DATE

3) {fully_qualified("inventory_snapshots")}  -- 1200 rows, daily snapshots (last 60 days)
   - snapshot_date     DATE
   - product_name      STRING   matches orders.product_name
   - warehouse_region  STRING   matches orders.warehouse_region
   - quantity_on_hand  INT64    0..5000
   - reorder_point     INT64
   - days_of_supply    FLOAT64
"""

SQL_GEN_SYSTEM = (
    SCHEMA_DOC
    + """

Rules for the SQL you generate:
- BigQuery standard SQL dialect.
- READ-ONLY. SELECT statements ONLY. Never write DML/DDL (no INSERT/UPDATE/DELETE/MERGE/DROP/CREATE/ALTER).
- Use ONLY the three tables listed above. No other tables, no information_schema, no auth.*.
- ALWAYS fully qualify table names as `project.dataset.table`.
- Always include LIMIT 500 unless the user explicitly asks for fewer.
- compliance_tier values include the parenthetical, e.g. 'Tier-1 (FDA-approved)'.
  When filtering by tier, match the leading 'Tier-1' / 'Tier-2' / 'Tier-3' with LIKE.
- For "Q1 2026" use the calendar quarter Jan-Mar 2026.
- Return ONLY the SQL string with no markdown fences, no explanation, no comments.
"""
)


class GeneratedSQL(BaseModel):
    sql: str = Field(description="A single BigQuery SELECT statement.")


def _sql_gen_llm() -> ChatVertexAI:
    return ChatVertexAI(
        model=GEMINI_PRO_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
        temperature=0,
        max_output_tokens=1024,
    )


def _summary_llm() -> ChatVertexAI:
    return ChatVertexAI(
        model=GEMINI_FLASH_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
        temperature=0,
        max_output_tokens=800,
    )


@observe(name="sql_agent.generate_sql")
def generate_sql(user_query: str) -> str:
    """LLM-only step: NL query → raw SQL string (not yet validated)."""
    llm = _sql_gen_llm().with_structured_output(GeneratedSQL)
    out: GeneratedSQL = llm.invoke(
        [("system", SQL_GEN_SYSTEM), ("human", user_query)]
    )
    return out.sql.strip()


@observe(name="sql_agent.summarize_results")
def summarize_results(user_query: str, sql: str, rows: list[dict], row_count: int) -> str:
    """Produce a 2-sentence NL summary of the rows for the end user."""
    # Truncate to first 10 rows for the prompt (token budget); cite the full count separately.
    sample = rows[:10]
    prompt = (
        f"User asked: {user_query}\n"
        f"Result: {row_count} rows. First {len(sample)} rows shown.\n"
        f"Sample rows (JSON):\n{sample}\n\n"
        "Write a concise (1-2 sentences) plain-English summary of these results for a "
        "business user. Mention specific numbers / names from the rows when relevant. "
        "Do NOT echo the SQL. Do NOT mention table names. If row_count is 0, say so."
    )
    msg = _summary_llm().invoke([("system", "You are a precise data analyst."), ("human", prompt)])
    return str(msg.content).strip()


@observe(name="sql_agent")
def run_sql_agent(user_query: str) -> SQLResult:
    """End-to-end: generate, validate, execute, summarize."""
    try:
        raw_sql = generate_sql(user_query)
    except Exception as exc:  # noqa: BLE001
        return SQLResult(error=f"SQL generation failed: {exc}", rows=[], row_count=0, columns=[])

    validation = validate_sql(raw_sql)
    if not validation.ok:
        return SQLResult(
            sql=raw_sql,
            error="Generated SQL failed validation: " + "; ".join(validation.errors),
            rows=[],
            row_count=0,
            columns=[],
        )

    exec_result = run_query(validation.fixed_sql)
    if "error" in exec_result and exec_result.get("error"):
        return SQLResult(
            sql=validation.fixed_sql,
            error=exec_result["error"],
            rows=[],
            row_count=0,
            columns=exec_result.get("columns", []),
        )

    if exec_result["row_count"] == 0:
        summary = "The query returned no rows."
    else:
        try:
            summary = summarize_results(
                user_query, validation.fixed_sql, exec_result["rows"], exec_result["row_count"]
            )
        except Exception as exc:  # noqa: BLE001
            summary = f"(Could not generate summary: {exc})"

    return SQLResult(
        sql=validation.fixed_sql,
        rows=exec_result["rows"],
        row_count=exec_result["row_count"],
        columns=exec_result["columns"],
        summary=summary,
    )


def _smoke() -> int:
    queries = [
        "How many suppliers do we have, and how many are Tier-1?",
        "What is the total spend per warehouse region in Q1 2026?",
        "List suppliers with defect rate above 5 percent.",
    ]
    for q in queries:
        print(f"\n=== {q}")
        r = run_sql_agent(q)
        if r.get("error"):
            print(f"  ERROR: {r['error']}")
            if r.get("sql"):
                print(f"  SQL:   {r['sql']}")
            continue
        print(f"  rows:    {r['row_count']}")
        print(f"  cols:    {r['columns']}")
        print(f"  summary: {r['summary']}")
        for row in r["rows"][:3]:
            print(f"     {row}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_smoke())
