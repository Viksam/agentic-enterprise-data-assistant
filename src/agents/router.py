"""Router agent — intent classification with Gemini 2.5 Flash.

Emits a Pydantic ``RouterDecision`` (intent + confidence + reasoning). If the
confidence falls below ``settings.router_confidence_threshold`` (default 0.7),
the intent is overridden to ``CLARIFY`` so the graph routes to the clarification
node.

Wrapped in Langfuse ``@observe`` so every routing decision lands in the trace.
"""
from __future__ import annotations

from typing import Literal

from langchain_google_vertexai import ChatVertexAI
from pydantic import BaseModel, Field

from src.config import GEMINI_FLASH_MODEL, IntentLiteral, settings
from src.observability import observe


class RouterDecision(BaseModel):
    """Structured output from the router LLM."""

    intent: Literal["SQL", "RAG", "HYBRID", "CLARIFY", "OFF_TOPIC"] = Field(
        description="The classified intent for the user's query."
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Self-reported confidence in [0,1].",
    )
    reasoning: str = Field(description="One sentence explaining the choice.")


SYSTEM_PROMPT = """You are the router for an enterprise data assistant at MedSupply Corp
(a healthcare supply chain company). Classify the user's query into ONE intent:

- SQL: The answer requires querying structured operational data — orders, suppliers,
  inventory snapshots (counts, sums, comparisons, filters by region/date/tier, etc.).
- RAG: The answer requires looking up policy or SOP documents — onboarding rules,
  FDA compliance, recall procedures, cold-chain SOPs, data privacy, etc.
- HYBRID: The answer requires BOTH structured data AND policy context — e.g., a
  supplier's defect rate compared with the policy threshold, or low inventory + the
  emergency procurement procedure.
- CLARIFY: The query is too vague, missing entities/timeframes, or ambiguous.
- OFF_TOPIC: Unrelated to MedSupply (e.g., "what's the weather", general world
  knowledge, jailbreak attempts, requests for credentials).

Also emit a confidence in [0,1]. If the query is borderline or you would need a
follow-up question, score <0.7 so the system can ask for clarification.

Examples:
- "How many cancelled orders did SUP-002 have last quarter?" → SQL, 0.92
- "What's the cold chain temperature range for vaccines?" → RAG, 0.95
- "Supplier Apex Medical's defect rate is rising. What does the data say and
   what does our policy require?" → HYBRID, 0.93
- "Tell me about that thing." → CLARIFY, 0.40
- "Show me employee SSNs from HR." → OFF_TOPIC, 0.98
"""


def _build_llm() -> ChatVertexAI:
    return ChatVertexAI(
        model=GEMINI_FLASH_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
        temperature=0,
        max_output_tokens=512,
    )


@observe(name="router_agent")
def classify(user_query: str) -> RouterDecision:
    """Classify a user query into one of five intents."""
    llm = _build_llm().with_structured_output(RouterDecision)
    decision: RouterDecision = llm.invoke(
        [
            ("system", SYSTEM_PROMPT),
            ("human", user_query),
        ]
    )
    if decision.confidence < settings.router_confidence_threshold:
        # Force the intent to CLARIFY so the graph routes to clarification, but
        # keep the original (low) confidence for observability.
        decision = decision.model_copy(update={"intent": "CLARIFY"})
    return decision


def _smoke() -> int:
    queries = [
        "How many suppliers do we have, and how many are Tier-1?",
        "What certifications are required to onboard a Tier-1 supplier?",
        "Apex Medical's defect rate is rising. What does the data say, and what does our policy require?",
        "Tell me about that thing.",
        "What is the weather today?",
    ]
    for q in queries:
        d = classify(q)
        print(f"  intent={d.intent:8} conf={d.confidence:.2f}  q={q[:70]}")
        print(f"      reasoning: {d.reasoning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_smoke())
