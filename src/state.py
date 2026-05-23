"""LangGraph state schema.

A single ``GraphState`` TypedDict is shared across every node. Each node mutates
only the fields it owns; fields used by parallel branches (HYBRID) live in
disjoint slots so default replace semantics work, except ``error_log`` which uses
an ``add``-reducer so parallel branches can append without clobbering each other.
"""
from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

IntentLiteral = Literal["SQL", "RAG", "HYBRID", "CLARIFY", "OFF_TOPIC"]


class SQLResult(TypedDict, total=False):
    """Output produced by the SQL agent."""

    sql: str  # validated SQL that was executed (never shown to end user)
    rows: list[dict[str, Any]]  # serialized rows (DataFrame → records)
    row_count: int
    columns: list[str]
    summary: str  # NL summary from Gemini
    error: str  # set on validation / execution failure


class RAGCitation(TypedDict):
    doc_name: str
    section: str


class RAGResult(TypedDict, total=False):
    """Output produced by the RAG agent."""

    chunks: list[dict[str, Any]]  # retrieved + reranked chunks (top-k after rerank)
    answer: str  # grounded answer with inline [DocName, Section] citations
    citations: list[RAGCitation]
    error: str


class GraphState(TypedDict, total=False):
    """The complete LangGraph state object."""

    # User input + pre-processing
    user_query: str
    sanitized_query: str
    prompt_injection_flagged: bool

    # Router output
    intent: IntentLiteral
    confidence: float
    router_reasoning: str

    # Specialist agent outputs (HYBRID writes both; SQL/RAG-only writes one)
    sql_result: SQLResult
    rag_result: RAGResult

    # Synthesis / final
    final_response: str
    citations: list[RAGCitation]

    # Observability
    trace_id: str

    # Parallel-safe error log (concurrent branches append cleanly)
    error_log: Annotated[list[str], operator.add]


__all__ = [
    "GraphState",
    "SQLResult",
    "RAGResult",
    "RAGCitation",
    "IntentLiteral",
]
