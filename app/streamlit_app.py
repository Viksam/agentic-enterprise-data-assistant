"""Streamlit chat UI for the agentic data assistant.

Sidebar:  RAG top-K, SQL row limit, synthesis model, show-internals toggle, sample-queries dropdown.
Main:     Title + chat history (st.session_state.messages) + chat_input.
Per-msg:  Intent badge, NL answer, 📊 Data, 📚 Sources, 🔍 Trace, internals.

Run with:
    uv run streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

# Make `src` importable when invoked as `streamlit run app/streamlit_app.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.graph import stream_query  # noqa: E402
from src.observability import trace_url  # noqa: E402


# ---- Static config ------------------------------------------------------

SAMPLE_QUERIES: list[tuple[str, str]] = [
    # (category, query)  - rendered in dropdown as "[CAT] query"
    ("SQL", "What is the total spend per warehouse region in Q1 2026?"),
    ("SQL", "List all suppliers with more than 3 cancelled orders."),
    ("SQL", "Which products have fewer than 10 days of supply in US-East?"),
    ("SQL", "Compare average lead time for Tier-1 vs Tier-2 suppliers."),
    ("SQL", "Show month-over-month order volume for the Pharma category."),
    ("RAG", "What certifications are required to onboard a new Tier-1 supplier?"),
    ("RAG", "Describe the cold chain temperature requirements for pharmaceutical storage."),
    ("RAG", "What is the escalation procedure when a recall affects more than 1,000 units?"),
    ("RAG", "Under what conditions can emergency procurement bypass the 3-quote rule?"),
    ("RAG", "How should PHI data be handled when sharing reports with external auditors?"),
    ("HYBRID", "List suppliers whose defect rate exceeds the policy threshold and explain what action our policy requires."),
    ("HYBRID", "We're low on N95 masks in US-West. What's current inventory, who can supply, and what's the emergency process?"),
    ("HYBRID", "Tier-3 supplier BioEquip has the lowest prices but their contract expires next month. Should we renew based on data and policy?"),
]

INTENT_BADGE_COLOR = {
    "SQL": "#1f6feb",       # blue
    "RAG": "#2da44e",       # green
    "HYBRID": "#8250df",    # purple
    "CLARIFY": "#bf8700",   # amber
    "OFF_TOPIC": "#cf222e", # red
}

NODE_DISPLAY = {
    "prompt_defense": "🛡️ Prompt defense",
    "router": "🧭 Router (Gemini 2.5 Flash)",
    "sql_agent": "🗃️ SQL agent (BigQuery)",
    "rag_agent": "📖 RAG agent (Chroma + cross-encoder)",
    "synthesis": "🧪 Synthesis agent",
    "clarify": "💬 Clarify",
    "output_safety": "🚦 Output safety",
}


# ---- Page setup ---------------------------------------------------------

st.set_page_config(
    page_title="MedSupply Data Assistant",
    page_icon="🏥",
    layout="wide",
)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None


# ---- Sidebar ------------------------------------------------------------

with st.sidebar:
    st.title("⚙️ Settings")
    st.caption("MedSupply Corp — Enterprise Data Assistant")

    st.session_state["top_k"] = st.slider("RAG Top-K (after rerank)", 1, 10, 5)
    st.session_state["row_limit"] = st.number_input(
        "SQL row limit", min_value=50, max_value=2000, value=500, step=50
    )
    st.session_state["model"] = st.selectbox(
        "Synthesis model", ["gemini-2.5-pro", "gemini-2.5-flash"], index=0
    )
    st.session_state["show_internals"] = st.toggle(
        "Show internals (raw SQL, raw chunks)", value=False
    )

    st.divider()
    st.caption("Try a sample query:")
    sample_choice = st.selectbox(
        "Sample queries",
        options=[""] + [f"[{cat}] {q}" for cat, q in SAMPLE_QUERIES],
        index=0,
        label_visibility="collapsed",
    )
    if sample_choice and st.button("Use this query →", use_container_width=True):
        # Strip the "[CAT] " prefix to get the raw query.
        st.session_state.pending_query = sample_choice.split("] ", 1)[1]

    st.divider()
    if st.button("Clear chat history", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ---- Header -------------------------------------------------------------

st.title("🏥 MedSupply Enterprise Data Assistant")
st.caption(
    "Multi-agent RAG + NLQ→SQL. Ask about orders, suppliers, inventory "
    "(BigQuery) or policy / SOP docs (FDA, cold-chain, recall, procurement, "
    "PHI), or a question that spans both (HYBRID)."
)


# ---- Rendering helpers --------------------------------------------------

def _intent_badge(intent: str | None, confidence: float | None) -> str:
    if not intent:
        return ""
    color = INTENT_BADGE_COLOR.get(intent, "#6e7681")
    conf_text = f" · {confidence:.2f}" if confidence is not None else ""
    return (
        f"<span style='background:{color};color:white;padding:3px 10px;"
        f"border-radius:6px;font-size:0.85em;font-weight:600;'>"
        f"{intent}{conf_text}</span>"
    )


def _render_assistant(state: dict[str, Any], node_timings: dict[str, float], show_internals: bool) -> None:
    intent = state.get("intent")
    confidence = state.get("confidence")
    body = state.get("final_response") or "(no response produced)"
    citations = state.get("citations") or []
    sql_result = state.get("sql_result") or {}
    rag_result = state.get("rag_result") or {}
    trace_id = state.get("trace_id")

    if intent:
        st.markdown(_intent_badge(intent, confidence), unsafe_allow_html=True)
    st.markdown(body)

    # 📊 Data expander
    if sql_result and sql_result.get("rows"):
        with st.expander(f"📊 Data ({sql_result.get('row_count', 0)} rows)"):
            df = pd.DataFrame(sql_result["rows"])
            st.dataframe(df, use_container_width=True, hide_index=True)
    elif sql_result and sql_result.get("error"):
        with st.expander("📊 Data (error)"):
            st.warning(sql_result["error"])

    # 📚 Sources expander
    if citations:
        with st.expander(f"📚 Sources ({len(citations)})"):
            for c in citations:
                st.markdown(
                    f"**{c.get('doc_name', '?')}** — _{c.get('section', '?')}_"
                )

    # 🔍 Trace expander
    if trace_id or node_timings:
        with st.expander("🔍 Trace"):
            if trace_id:
                st.markdown(f"**Langfuse trace:** [{trace_id}]({trace_url(trace_id)})")
            if node_timings:
                timings_df = pd.DataFrame(
                    [
                        {"Step": NODE_DISPLAY.get(n, n), "Elapsed (s)": round(t, 2)}
                        for n, t in node_timings.items()
                        if n != "__done__"
                    ]
                )
                st.dataframe(timings_df, use_container_width=True, hide_index=True)

    # Internals
    if show_internals:
        with st.expander("🔧 Internals (raw SQL, raw chunks, error_log)"):
            if sql_result.get("sql"):
                st.markdown("**Validated SQL:**")
                st.code(sql_result["sql"], language="sql")
            if rag_result.get("chunks"):
                st.markdown(f"**Top-{len(rag_result['chunks'])} chunks after rerank:**")
                for i, ch in enumerate(rag_result["chunks"], start=1):
                    st.markdown(
                        f"_{i}. ({ch.get('doc_name', '?')}, {ch.get('section', '?')}) — "
                        f"distance {ch.get('distance', 0):.3f}_"
                    )
                    st.text(ch.get("text", "")[:500] + ("..." if len(ch.get("text", "")) > 500 else ""))
            errs = state.get("error_log") or []
            if errs:
                st.markdown("**error_log:**")
                for e in errs:
                    st.markdown(f"- `{e}`")


# ---- Render existing history -------------------------------------------

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            _render_assistant(
                msg["state"],
                msg.get("node_timings", {}),
                st.session_state.get("show_internals", False),
            )


# ---- Input ------------------------------------------------------------

user_input = st.chat_input("Ask me about orders, suppliers, inventory, or policies…")
if not user_input and st.session_state.get("pending_query"):
    user_input = st.session_state.pending_query
    st.session_state.pending_query = None


if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        status = st.status("Routing your query…", expanded=True)
        node_timings: dict[str, float] = {}
        final_state: dict[str, Any] = {}

        try:
            for node_name, payload in stream_query(user_input):
                if node_name == "__done__":
                    final_state = payload
                    break
                elapsed = payload.pop("_elapsed_s", 0.0)
                node_timings[node_name] = elapsed
                label = NODE_DISPLAY.get(node_name, node_name)
                status.update(label=f"{label} done in {elapsed:.1f}s", state="running")
                status.write(f"✓ {label}  ({elapsed:.1f}s)")
            status.update(label="Done", state="complete", expanded=False)
        except Exception as exc:  # noqa: BLE001
            status.update(label=f"Error: {exc}", state="error", expanded=True)
            final_state = {"final_response": f"⚠️ The graph raised an exception: `{exc}`"}

        _render_assistant(
            final_state, node_timings, st.session_state.get("show_internals", False)
        )

    st.session_state.messages.append(
        {"role": "assistant", "state": final_state, "node_timings": node_timings}
    )
