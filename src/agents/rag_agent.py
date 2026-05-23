"""RAG agent — retrieve, rerank, ground.

Pipeline:
  1. Embed the user query (text-embedding-005, 768-dim).
  2. Retrieve top-K=10 chunks from ChromaDB via cosine distance.
  3. Re-score with cross-encoder/ms-marco-MiniLM-L-6-v2 and keep top-N=5.
  4. Gemini 2.5 Pro generates a grounded answer where every claim cites
     ``[DocName, Section]`` inline. If the answer can't be supported from
     the chunks, the model says so explicitly.

The cross-encoder is module-level cached so repeated calls reuse a single
process-wide model instance.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any

from langchain_google_vertexai import ChatVertexAI
from sentence_transformers import CrossEncoder

from src.config import GEMINI_PRO_MODEL, RERANKER_MODEL, settings
from src.observability import observe
from src.state import RAGCitation, RAGResult
from src.tools.vector_store import Chunk, similarity_search


@lru_cache(maxsize=1)
def _reranker() -> CrossEncoder:
    return CrossEncoder(RERANKER_MODEL)


def _grounding_llm() -> ChatVertexAI:
    return ChatVertexAI(
        model=GEMINI_PRO_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
        temperature=0,
        max_output_tokens=2048,
    )


GROUNDING_SYSTEM = """You are an enterprise policy assistant for MedSupply Corp.

You are given a question and a set of policy chunks. Each chunk's header tells you
its DocName and Section. Answer the question using ONLY the information in those
chunks. Follow these rules strictly:

- Every factual claim MUST end with an inline citation. The citation format is
  EXACTLY: [<doc-name>, <section>]
  Example: [Emergency Procurement Standard Operating Procedure, 3. Bypassed Controls]
  Do NOT include the labels "DocName:" or "Section:" inside the brackets. Use just
  the doc name string then a comma then the section string.
- Use the doc name and section exactly as given in the chunk headers — do not
  paraphrase or shorten them.
- If the chunks do not contain the information needed to answer, reply exactly:
  "Not covered in policy documents."
- Do NOT invent thresholds, numbers, or procedures that aren't in the chunks.
- Keep the answer concise (2-6 sentences). Prefer bullet points for lists.
"""


@observe(name="rag_agent.retrieve")
def retrieve_chunks(query: str, k: int) -> list[Chunk]:
    return similarity_search(query, k=k)


@observe(name="rag_agent.rerank")
def rerank_chunks(query: str, chunks: list[Chunk], top_n: int) -> list[Chunk]:
    if not chunks:
        return []
    pairs = [(query, c.text) for c in chunks]
    scores = _reranker().predict(pairs)
    ranked = sorted(zip(scores, chunks), key=lambda pair: pair[0], reverse=True)
    return [c for _, c in ranked[:top_n]]


@observe(name="rag_agent.ground")
def ground_answer(query: str, chunks: list[Chunk]) -> str:
    if not chunks:
        return "Not covered in policy documents."
    # Use a header like "CHUNK A | (DocName, Section)" so the model has a
    # short reference identifier without overloading the [ ] citation format.
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    formatted = "\n\n".join(
        f"CHUNK {letters[i]} | DocName: {c.doc_name} | Section: {c.section}\n{c.text}"
        for i, c in enumerate(chunks)
    )
    prompt = (
        f"Question:\n{query}\n\n"
        f"Policy chunks (each chunk's DocName and Section is provided in the header):\n{formatted}\n\n"
        "Answer (remember: every claim must end with [DocName, Section] — use the exact "
        "DocName and Section strings from the chunk headers above):"
    )
    msg = _grounding_llm().invoke([("system", GROUNDING_SYSTEM), ("human", prompt)])
    return str(msg.content).strip()


@observe(name="rag_agent")
def run_rag_agent(user_query: str) -> RAGResult:
    """End-to-end: embed → retrieve → rerank → ground."""
    try:
        retrieved = retrieve_chunks(user_query, k=settings.rag_retrieve_k)
    except Exception as exc:  # noqa: BLE001
        return RAGResult(error=f"Retrieval failed: {exc}", chunks=[], answer="", citations=[])

    top = rerank_chunks(user_query, retrieved, top_n=settings.rag_top_k)

    try:
        answer = ground_answer(user_query, top)
    except Exception as exc:  # noqa: BLE001
        return RAGResult(error=f"Grounding failed: {exc}", chunks=[c.to_dict() for c in top], answer="", citations=[])

    # Dedup citations preserving order
    seen: set[tuple[str, str]] = set()
    citations: list[RAGCitation] = []
    for c in top:
        key = (c.doc_name, c.section)
        if key in seen:
            continue
        seen.add(key)
        citations.append(RAGCitation(doc_name=c.doc_name, section=c.section))

    return RAGResult(
        chunks=[c.to_dict() for c in top],
        answer=answer,
        citations=citations,
    )


def _smoke() -> int:
    queries = [
        "What certifications are required to onboard a new Tier-1 supplier?",
        "Describe the cold chain temperature requirements for pharmaceutical storage.",
        "Under what conditions can emergency procurement bypass the 3-quote rule?",
    ]
    for q in queries:
        print(f"\n=== {q}")
        r = run_rag_agent(q)
        if r.get("error"):
            print(f"  ERROR: {r['error']}")
            continue
        print(f"  citations: {[(c['doc_name'], c['section']) for c in r['citations']]}")
        print(f"  answer:\n{r['answer']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_smoke())
