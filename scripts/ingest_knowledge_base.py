"""Chunk + embed + index the 8 provided policy documents.

Walks `data/knowledge_base/*.md`, splits each into 400-token chunks (50 overlap)
with section tracking from `## ` headings, embeds via Vertex AI `text-embedding-005`,
and writes everything into a persistent ChromaDB collection at `./chroma_db/`.

Idempotent: the collection is dropped + recreated each run.

Run:
    uv run python scripts/ingest_knowledge_base.py

Also pre-warms the reranker cross-encoder (downloads ~90 MB on first run) so
Phase 2 smoke tests aren't blocked by a long first-call latency.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import chromadb
from langchain_google_vertexai import VertexAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import (  # noqa: E402
    EMBEDDING_MODEL,
    KB_CHUNK_OVERLAP,
    KB_CHUNK_SIZE,
    RERANKER_MODEL,
    settings,
)

KB_DIR = Path(__file__).resolve().parent.parent / "data" / "knowledge_base"

H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
H2_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class Section:
    title: str
    body: str


def extract_doc_title(text: str, fallback: str) -> str:
    """Return the H1 heading text, or the filename stem if none."""
    m = H1_RE.search(text)
    if m:
        return m.group(1).strip()
    return fallback


def split_by_section(text: str) -> list[Section]:
    """Split a markdown doc by `## ` headings.

    Content before the first `## ` heading goes under section title 'Preamble'.
    """
    out: list[Section] = []
    matches = list(H2_RE.finditer(text))
    if not matches:
        return [Section(title="Body", body=text.strip())]

    preamble = text[: matches[0].start()].strip()
    if preamble:
        out.append(Section(title="Preamble", body=preamble))

    for i, m in enumerate(matches):
        title = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        if body:
            out.append(Section(title=title, body=body))
    return out


def iter_chunks(
    docs: Iterable[Path],
    splitter: RecursiveCharacterTextSplitter,
) -> list[dict]:
    """Yield chunk dicts with ids, text, and metadata."""
    chunks: list[dict] = []
    for path in docs:
        text = path.read_text(encoding="utf-8")
        doc_title = extract_doc_title(text, fallback=path.stem)
        doc_filename = path.name

        sections = split_by_section(text)
        per_doc_idx = 0
        for sec in sections:
            for sub in splitter.split_text(sec.body):
                chunk_id = f"{path.stem}::{per_doc_idx:03d}"
                chunks.append(
                    {
                        "id": chunk_id,
                        "text": sub,
                        "metadata": {
                            "doc_name": doc_title,
                            "doc_file": doc_filename,
                            "section": sec.title,
                            "chunk_index": per_doc_idx,
                        },
                    }
                )
                per_doc_idx += 1
        print(f"  {path.name}: {per_doc_idx} chunks (title='{doc_title}')")
    return chunks


def embed_batched(
    embedder: VertexAIEmbeddings, texts: list[str], batch_size: int = 20
) -> list[list[float]]:
    out: list[list[float]] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        out.extend(embedder.embed_documents(batch))
        print(f"    embedded {min(i + batch_size, len(texts))}/{len(texts)}")
    return out


def prewarm_cross_encoder() -> None:
    """Trigger sentence-transformers to download the reranker model."""
    print(f"Pre-warming cross-encoder ({RERANKER_MODEL})...")
    from sentence_transformers import CrossEncoder

    model = CrossEncoder(RERANKER_MODEL)
    _ = model.predict([("test query", "test document")])
    print("  ready.")


def main() -> int:
    if not KB_DIR.is_dir():
        print(f"ERROR: knowledge base directory not found at {KB_DIR}", file=sys.stderr)
        return 1

    md_files = sorted(KB_DIR.glob("*.md"))
    if not md_files:
        print(f"ERROR: no markdown files in {KB_DIR}", file=sys.stderr)
        return 1
    print(f"Found {len(md_files)} markdown documents in {KB_DIR}")

    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        chunk_size=KB_CHUNK_SIZE,
        chunk_overlap=KB_CHUNK_OVERLAP,
    )

    print("\nChunking documents...")
    chunks = iter_chunks(md_files, splitter)
    print(f"\nTotal chunks: {len(chunks)}")

    print(f"\nEmbedding with Vertex AI '{EMBEDDING_MODEL}' "
          f"(project={settings.gcp_project}, region={settings.gcp_region})...")
    embedder = VertexAIEmbeddings(
        model_name=EMBEDDING_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
    )
    vectors = embed_batched(embedder, [c["text"] for c in chunks])
    print(f"  embedded {len(vectors)} chunks (dim={len(vectors[0])})")

    persist_dir = settings.chroma_persist_dir
    collection_name = settings.chroma_collection
    print(f"\nWriting to ChromaDB at {persist_dir} (collection={collection_name})...")
    client = chromadb.PersistentClient(path=persist_dir)
    try:
        client.delete_collection(collection_name)
        print("  existing collection deleted")
    except Exception:
        pass
    collection = client.create_collection(name=collection_name)
    collection.add(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c["metadata"] for c in chunks],
        embeddings=vectors,
    )
    print(f"  wrote {collection.count()} chunks")

    # Sanity query: should surface FDA-related chunks (docs 01, 02).
    print("\nSanity query: 'FDA approval requirements'")
    sample = collection.query(query_embeddings=[embedder.embed_query("FDA approval requirements")], n_results=3)
    for i, (doc, meta, dist) in enumerate(
        zip(sample["documents"][0], sample["metadatas"][0], sample["distances"][0])
    ):
        snippet = doc[:80].replace("\n", " ")
        print(f"  [{i}] dist={dist:.3f} doc='{meta['doc_name']}' section='{meta['section']}' :: {snippet}...")

    print()
    prewarm_cross_encoder()

    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
