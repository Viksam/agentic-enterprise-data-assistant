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

import time
import uuid
from functools import lru_cache
from typing import Any, Iterator

from langgraph.graph import END, START, StateGraph

from src.agents.router import classify
from src.agents.sql_agent import run_sql_agent
from src.agents.rag_agent import run_rag_agent
from src.agents.synthesis import run_synthesis
from src.guardrails.output_safety import sanitize_response
from src.observability import get_langfuse_callback_handler, observe, trace_url
from src.state import GraphState
from src.tools.prompt_defense import detect as detect_injection


# ---- Nodes -------------------------------------------------------------

@observe(name="graph.prompt_defense")
def prompt_defense_node(state: GraphState) -> dict[str, Any]:
    """Run the 2-layer injection defense (regex + LLM classifier).

    On flag: set ``prompt_injection_flagged=True`` and append the reason to
    ``error_log`` so the trace shows exactly what tripped. Routing then sends
    the request to ``clarify`` (which emits a refusal) instead of the router.
    """
    query = state.get("user_query", "")
    verdict = detect_injection(query)
    update: dict[str, Any] = {
        "sanitized_query": query,
        "prompt_injection_flagged": verdict.flagged,
    }
    if verdict.flagged:
        update["error_log"] = [f"prompt_defense flagged: {verdict.reason_summary}"]
    return update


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
    sql_result = state.get("sql_result", {}) or {}
    rag_result = state.get("rag_result", {}) or {}
    citations = rag_result.get("citations", [])

    try:
        out = run_synthesis(state["user_query"], sql_result, rag_result)
    except Exception as exc:  # noqa: BLE001
        out = None
        err = f"synthesis raised: {exc}"
    else:
        err = None if out is not None else "synthesis returned no structured output"

    if out is None:
        # Fallback: surface both inputs side-by-side rather than fail the query.
        body = (
            "**Data:** " + (sql_result.get("summary") or "(no data summary)") + "\n\n"
            "**Policy:** " + (rag_result.get("answer") or "(no policy answer)")
        )
        return {
            "final_response": body,
            "citations": citations,
            "error_log": [err] if err else [],
        }

    body_parts: list[str] = [out.unified_response]
    if out.contradictions:
        body_parts.append("**Contradictions flagged:**")
        body_parts.extend(f"- {c}" for c in out.contradictions)
    if out.recommended_actions:
        body_parts.append("**Recommended actions:**")
        body_parts.extend(f"- {a}" for a in out.recommended_actions)
    return {
        "final_response": "\n\n".join(body_parts),
        "citations": citations,
    }


@observe(name="graph.clarify")
def clarify_node(state: GraphState) -> dict[str, Any]:
    if state.get("prompt_injection_flagged"):
        msg = (
            "This request was rejected by the safety filter. "
            "I can only answer legitimate questions about MedSupply Corp's "
            "operational data (orders, suppliers, inventory) and policy "
            "documents. Please rephrase your question if it was unintended."
        )
        return {"final_response": msg, "citations": []}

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
    """Populate ``final_response`` (for non-HYBRID paths) and sanitize it.

    Two-step:
      1. Pick the right source for ``final_response`` based on intent (if
         a previous node hasn't set it).
      2. Apply ``sanitize_response`` to redact PII + strip any raw SQL that
         may have leaked into the user-facing text.
    """
    update: dict[str, Any] = {}

    final_text = state.get("final_response")
    citations = state.get("citations") or []

    if not final_text:
        intent = state.get("intent")
        if intent == "SQL":
            sql = state.get("sql_result", {})
            if sql.get("error"):
                final_text = f"Could not answer from the database: {sql['error']}"
            else:
                final_text = sql.get("summary", "Query completed but no summary available.")
        elif intent == "RAG":
            rag = state.get("rag_result", {})
            if rag.get("error"):
                final_text = f"Could not answer from policy documents: {rag['error']}"
            else:
                final_text = rag.get("answer", "(no answer)")
                citations = rag.get("citations", [])
        else:
            final_text = "(no response produced)"

    safety = sanitize_response(final_text)
    update["final_response"] = safety.safe_text
    update["citations"] = citations
    if safety.pii.any or safety.sql_stripped:
        breakdown = {**safety.pii.counts, "raw_sql": safety.sql_stripped}
        update["error_log"] = [f"output_safety scrubbed: {breakdown}"]
    return update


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


def stream_query(query: str) -> Iterator[tuple[str, dict[str, Any]]]:
    """Stream per-node updates as the graph executes.

    Yields ``(node_name, payload)`` tuples while the graph runs. For each
    completed node, ``payload`` is the state delta returned by that node plus
    a synthetic ``_elapsed_s`` key with the time since the previous yield
    (useful for per-agent latency display in the UI).

    Terminates with a single ``("__done__", final_state)`` tuple containing
    the merged final state, including ``trace_id`` if Langfuse returned one.
    """
    handler = get_langfuse_callback_handler()
    state: GraphState = {"user_query": query, "error_log": []}
    config = {"callbacks": [handler], "run_name": "agentic_query"}

    final_state: dict[str, Any] = dict(state)
    last_tick = time.time()
    for chunk in _graph().stream(state, config=config, stream_mode="updates"):  # type: ignore[arg-type]
        for node_name, update in chunk.items():
            now = time.time()
            payload = dict(update) if isinstance(update, dict) else {"_value": update}
            payload["_elapsed_s"] = now - last_tick
            last_tick = now
            yield node_name, payload
            if isinstance(update, dict):
                final_state.update(update)

    trace_id = getattr(handler, "trace_id", None) or getattr(getattr(handler, "trace", None), "id", None)
    if trace_id:
        final_state["trace_id"] = trace_id
    yield "__done__", final_state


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
