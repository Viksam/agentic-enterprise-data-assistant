"""Synthesis agent — reconcile SQL data with policy context in HYBRID mode.

Takes both ``sql_result`` and ``rag_result`` from the parallel branches and
produces a single executive answer. Uses Gemini 2.5 Pro with structured output
so we always get back ``unified_response`` + a list of contradictions + a list
of recommended actions, regardless of whether the data and policy agree.
"""
from __future__ import annotations

from langchain_google_vertexai import ChatVertexAI
from pydantic import BaseModel, Field

from src.config import GEMINI_PRO_MODEL, settings
from src.observability import observe
from src.state import RAGResult, SQLResult


class SynthesisOutput(BaseModel):
    unified_response: str = Field(
        description=(
            "Executive answer (markdown) reconciling data with policy. Use the "
            "[DocName, Section] citation format inline whenever you reference policy."
        )
    )
    contradictions: list[str] = Field(
        default_factory=list,
        description=(
            "Specific tensions where the data does not align with the policy expectation "
            "(e.g., 'data shows defect rate 7.2% but policy threshold is 5%'). Empty if "
            "everything is consistent."
        ),
    )
    recommended_actions: list[str] = Field(
        default_factory=list,
        description=(
            "Concrete next steps for the operator. Each item is a short imperative "
            "sentence (e.g., 'Schedule on-site audit of SUP-009 within 30 days')."
        ),
    )


SYSTEM_PROMPT = """You are the synthesis agent for MedSupply Corp's enterprise
data assistant. You receive two inputs:

  (A) SQL data — a natural-language summary plus a sample of rows from BigQuery.
  (B) Policy context — a grounded answer with [DocName, Section] citations.

Your job is to produce a single executive response that:

1. Reconciles the data with the policy. State the numbers AND the policy
   requirement together so the reader sees both sides.
2. Flags contradictions explicitly. If the data violates a policy threshold or
   shows a state that the policy says requires action, call it out — don't bury
   it. List each contradiction in the `contradictions` field as a self-contained
   sentence.
3. Recommends concrete next steps in `recommended_actions`. Reference the
   relevant supplier_id / product / region / threshold when applicable.
4. Keeps every policy claim cited inline using [DocName, Section] exactly. Do
   NOT cite data — the data section speaks for itself.
5. Does not invent thresholds or facts that aren't in either input. If you don't
   have enough to answer either side, say so.
"""


def _build_llm() -> ChatVertexAI:
    return ChatVertexAI(
        model=GEMINI_PRO_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
        temperature=0,
        max_output_tokens=2048,
    )


def _render_inputs(sql_result: SQLResult, rag_result: RAGResult) -> str:
    parts: list[str] = []

    parts.append("=== (A) SQL DATA ===")
    if sql_result.get("error"):
        parts.append(f"[error] {sql_result['error']}")
    else:
        parts.append(f"Summary: {sql_result.get('summary', '(no summary)')}")
        parts.append(f"row_count: {sql_result.get('row_count', 0)}")
        parts.append(f"columns:   {sql_result.get('columns', [])}")
        sample_rows = sql_result.get("rows", [])[:10]
        parts.append(f"rows (first {len(sample_rows)} of {sql_result.get('row_count', 0)}):")
        for row in sample_rows:
            parts.append(f"  {row}")

    parts.append("\n=== (B) POLICY CONTEXT ===")
    if rag_result.get("error"):
        parts.append(f"[error] {rag_result['error']}")
    else:
        parts.append(rag_result.get("answer", "(no answer)"))
        cites = rag_result.get("citations", [])
        if cites:
            cite_lines = ", ".join(f"[{c['doc_name']}, {c['section']}]" for c in cites)
            parts.append(f"citations: {cite_lines}")

    return "\n".join(parts)


@observe(name="synthesis_agent")
def run_synthesis(user_query: str, sql_result: SQLResult, rag_result: RAGResult) -> SynthesisOutput:
    """Combine SQL + RAG outputs into a single executive answer."""
    llm = _build_llm().with_structured_output(SynthesisOutput)
    rendered = _render_inputs(sql_result, rag_result)
    out: SynthesisOutput = llm.invoke(
        [
            ("system", SYSTEM_PROMPT),
            ("human", f"User question:\n{user_query}\n\n{rendered}"),
        ]
    )
    return out


def _smoke() -> int:
    # Stub HYBRID inputs simulating "Apex Medical defect rate / what does policy say".
    sql_result: SQLResult = {
        "sql": "SELECT * FROM suppliers WHERE supplier_name = 'Apex Medical'",
        "rows": [
            {
                "supplier_id": "SUP-002",
                "supplier_name": "Apex Medical",
                "country": "USA",
                "compliance_tier": "Tier-1 (FDA-approved)",
                "defect_rate_pct": 7.2,
                "avg_lead_time_days": 12,
                "contract_expiry": "2026-06-30",
            }
        ],
        "row_count": 1,
        "columns": ["supplier_id", "supplier_name", "country", "compliance_tier", "defect_rate_pct", "avg_lead_time_days", "contract_expiry"],
        "summary": "Apex Medical (SUP-002, USA, Tier-1) has a current defect rate of 7.2% and 12-day average lead time.",
    }
    rag_result: RAGResult = {
        "chunks": [],
        "answer": (
            "Suppliers with a defect rate above 5% over the trailing 12 months trigger a "
            "Level-2 escalation review and on-site audit "
            "[Supplier Performance Review Framework, Escalation Thresholds]. "
            "Tier-1 suppliers are expected to maintain a defect rate below 3% "
            "[Supplier Onboarding Policy, 3. Compliance Tier Definitions]."
        ),
        "citations": [
            {"doc_name": "Supplier Performance Review Framework", "section": "Escalation Thresholds"},
            {"doc_name": "Supplier Onboarding Policy", "section": "3. Compliance Tier Definitions"},
        ],
    }
    out = run_synthesis(
        "Apex Medical's defect rate is rising. What does the data say and what does our policy require?",
        sql_result,
        rag_result,
    )
    print("=== UNIFIED RESPONSE ===")
    print(out.unified_response)
    print("\n=== CONTRADICTIONS ===")
    for c in out.contradictions:
        print(f"  - {c}")
    print("\n=== RECOMMENDED ACTIONS ===")
    for a in out.recommended_actions:
        print(f"  - {a}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_smoke())
