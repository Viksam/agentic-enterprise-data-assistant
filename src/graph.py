"""LangGraph wiring + ``run_query()`` entrypoint.

Graph topology::

    START
      v
    prompt_defense   (Phase 4 will add real defense; pass-through for now)
      v
    router           (Gemini 2.5 Flash, RouterDecision + confidence gate)
      v
    +-------+---------+----------+----------+
    |       |         |          |          |
    SQL     RAG     HYBRID     CLARIFY    OFF_TOPIC
    |       |    /        \       \        /
    v       v   v          v       v      v
   sql    rag  sql        rag    clarify
    \   /     \           /         \
     \ /        \       /            v
      v          synthesis        output_safety
      v             v
    output_safety   output_safety
      v             v
     END           END

Specifics:
- After the router, an intent-driven router function can fan out to BOTH
  sql_agent and rag_agent (HYBRID returns a list of two node names — LangGraph
  runs them in parallel because the GraphState has disjoint slots for them).
- After sql_agent / rag_agent, a conditional edge routes to ``synthesis`` if
  intent is HYBRID, otherwise to ``output_safety``. LangGraph's join semantics
  ensure synthesis waits for both parents to complete before firing.
- ``output_safety`` populates ``final_response`` for SQL-only / RAG-only paths
  (synthesis already sets it for HYBRID). Phase 4 will extend it with PII
  redaction.
- ``run_query(query)`` invokes with a Langfuse ``CallbackHandler`` so the
  whole graph emits as one trace; the trace_id is captured and stored in
  the returned state.
"""
from __future__ import annotations

import uuid
from functools import lru_cache
from typing import Any

from langgraph.graph import END, START, StateGraph

from src.agents.router import classify
from src.agents.sql_agent import run_sql_agent
from src.agents.rag_agent import run_rag_agent
from src.agents.synthesis import run_synthesis
from src.observability import get_langfuse_callback_handler, observe, trace_url
from src.state import GraphState


# ---- Nodes -------------------------------------------------------------

@observe(name="graph.prompt_defense")
def prompt_defense_node(state: GraphState) -> dict[str, Any]:
    """Phase 4 will add 2-layer injection defense here. Pass-through stub."""
    return {
        "sanitized_query": state.get("user_query", ""),
        "prompt_injection_flagged": False,
    }


@observe(name="graph.router")
def router_node(state: GraphState) -> dict[str, Any]:
    decision = classify(state.get("sanitized_query") or state["user_query"])
    return {
        "intent": decision.intent,
        "confidence": decision.confidence,
        "router_reasoning": decision.reasoning,
    }


@observe(name="graph.sql_agent")
def sql_agent_node(state: GraphState) -> dict[str, Any]:
    result = run_sql_agent(state.get("sanitized_query") or state["user_query"])
    return {"sql_result": result}


@observe(name="graph.rag_agent")
def rag_agent_node(state: GraphState) -> dict[str, Any]:
    result = run_rag_agent(state.get("sanitized_query") or state["user_query"])
    return {"rag_result": result}


@observe(name="graph.synthesis")
def synthesis_node(state: GraphState) -> dict[str, Any]:
    out = run_synthesis(
        state["user_query"],
        state.get("sql_result", {}),
        state.get("rag_result", {}),
    )
    body_parts: list[str] = [out.unified_response]
    if out.contradictions:
        body_parts.append("**Contradictions flagged:**")
        body_parts.extend(f"- {c}" for c in out.contradictions)
    if out.recommended_actions:
        body_parts.append("**Recommended actions:**")
        body_parts.extend(f"- {a}" for a in out.recommended_actions)
    citations = state.get("rag_result", {}).get("citations", [])
    return {
        "final_response": "\n\n".join(body_parts),
        "citations": citations,
    }


@observe(name="graph.clarify")
def clarify_node(state: GraphState) -> dict[str, Any]:
    intent = state.get("intent")
    if intent == "OFF_TOPIC":
        msg = (
            "I can only help with MedSupply Corp data and policies. "
            "Try asking about orders, suppliers, inventory, or policy documents "
            "(FDA compliance, cold chain, recall, procurement, etc.)."
        )
    else:
        reasoning = state.get("router_reasoning") or ""
        msg = (
            "I need a bit more detail to answer accurately. "
            "Could you specify the supplier, product, region, or time range "
            "you're asking about?"
        )
        if reasoning:
            msg += f"\n\n_(Reason: {reasoning})_"
    return {"final_response": msg, "citations": []}


@observe(name="graph.output_safety")
def output_safety_node(state: GraphState) -> dict[str, Any]:
    """Populate final_response for non-HYBRID paths. Phase 4 will add PII redaction."""
    # If a downstream node already set final_response (synthesis, clarify), pass through.
    if state.get("final_response"):
        return {}

    intent = state.get("intent")
    if intent == "SQL":
        sql = state.get("sql_result", {})
        if sql.get("error"):
            return {"final_response": f"Could not answer from the database: {sql['error']}"}
        return {
            "final_response": sql.get("summary", "Query completed but no summary available."),
            "citations": [],
        }
    if intent == "RAG":
        rag = state.get("rag_result", {})
        if rag.get("error"):
            return {"final_response": f"Could not answer from policy documents: {rag['error']}"}
        return {
            "final_response": rag.get("answer", "(no answer)"),
            "citations": rag.get("citations", []),
        }
    return {"final_response": "(no response produced)"}


# ---- Routing -----------------------------------------------------------

def _route_after_defense(state: GraphState) -> str:
    if state.get("prompt_injection_flagged"):
        return "clarify"
    return "router"


def _route_after_router(state: GraphState) -> list[str]:
    """Returns a list — for HYBRID the list has two names → parallel fan-out."""
    intent = state.get("intent")
    if intent == "SQL":
        return ["sql_agent"]
    if intent == "RAG":
        return ["rag_agent"]
    if intent == "HYBRID":
        return ["sql_agent", "rag_agent"]
    # CLARIFY / OFF_TOPIC / anything unexpected
    return ["clarify"]


def _route_after_specialist(state: GraphState) -> str:
    return "synthesis" if state.get("intent") == "HYBRID" else "output_safety"


# ---- Build -------------------------------------------------------------

@lru_cache(maxsize=1)
def _graph():
    builder = StateGraph(GraphState)

    builder.add_node("prompt_defense", prompt_defense_node)
    builder.add_node("router", router_node)
    builder.add_node("sql_agent", sql_agent_node)
    builder.add_node("rag_agent", rag_agent_node)
    builder.add_node("synthesis", synthesis_node)
    builder.add_node("clarify", clarify_node)
    builder.add_node("output_safety", output_safety_node)

    builder.add_edge(START, "prompt_defense")
    builder.add_conditional_edges(
        "prompt_defense", _route_after_defense, ["router", "clarify"]
    )
    builder.add_conditional_edges(
        "router",
        _route_after_router,
        ["sql_agent", "rag_agent", "clarify"],
    )
    builder.add_conditional_edges(
        "sql_agent", _route_after_specialist, ["synthesis", "output_safety"]
    )
    builder.add_conditional_edges(
        "rag_agent", _route_after_specialist, ["synthesis", "output_safety"]
    )
    builder.add_edge("synthesis", "output_safety")
    builder.add_edge("clarify", "output_safety")
    builder.add_edge("output_safety", END)
    return builder.compile()


# ---- Public entrypoint -------------------------------------------------

def run_query(query: str) -> GraphState:
    """Run a user query end-to-end through the agent graph.

    Returns the final ``GraphState`` (typed dict). ``final_response`` is the
    user-facing answer; ``trace_id`` is the Langfuse trace id (build the UI
    URL with ``observability.trace_url``).
    """
    handler = get_langfuse_callback_handler()
    # Stable session id for grouping retries in Langfuse, if useful.
    session_id = str(uuid.uuid4())

    state: GraphState = {
        "user_query": query,
        "error_log": [],
    }
    config = {
        "callbacks": [handler],
        "metadata": {"session_id": session_id},
        "run_name": "agentic_query",
    }

    result: GraphState = _graph().invoke(state, config=config)  # type: ignore[arg-type]

    # Pull the trace id back out of the handler (Langfuse v2 stores it after the run).
    trace_id = getattr(handler, "trace_id", None) or getattr(getattr(handler, "trace", None), "id", None)
    if trace_id:
        result["trace_id"] = trace_id
    return result


def _smoke() -> int:
    """End-to-end smoke: one query per intent."""
    queries = [
        ("SQL",    "How many suppliers do we have, and how many are Tier-1?"),
        ("RAG",    "What certifications are required to onboard a new Tier-1 supplier?"),
        ("HYBRID", "List suppliers whose defect rate exceeds the policy threshold and explain what action our policy requires."),
        ("CLARIFY","Tell me about the situation."),
    ]
    for label, q in queries:
        print(f"\n=== [{label}] {q}")
        state = run_query(q)
        print(f"  intent        : {state.get('intent')}  (conf={state.get('confidence')})")
        if state.get("trace_id"):
            print(f"  trace         : {trace_url(state['trace_id'])}")
        cites = state.get("citations") or []
        if cites:
            print(f"  citations     : {[(c['doc_name'], c['section']) for c in cites]}")
        body = state.get("final_response") or ""
        print(f"  final_response:\n{body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_smoke())
