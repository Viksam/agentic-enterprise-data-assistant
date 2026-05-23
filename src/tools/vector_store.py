"""ChromaDB persistent vector store + similarity search.

Wraps the persistent Chroma collection seeded by ``scripts/ingest_knowledge_base.py``
(collection ``policy_docs`` at ``./chroma_db/``). Returns typed ``Chunk`` objects
so downstream agents don't depend on Chroma's raw payload format.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any

import chromadb
from langchain_google_vertexai import VertexAIEmbeddings

from src.config import EMBEDDING_MODEL, settings


@dataclass
class Chunk:
    text: str
    doc_name: str
    section: str
    chunk_index: int
    distance: float
    chunk_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@lru_cache(maxsize=1)
def _client() -> chromadb.api.ClientAPI:
    return chromadb.PersistentClient(path=settings.chroma_persist_dir)


@lru_cache(maxsize=1)
def _collection() -> chromadb.api.models.Collection.Collection:
    return _client().get_collection(name=settings.chroma_collection)


@lru_cache(maxsize=1)
def _embedder() -> VertexAIEmbeddings:
    return VertexAIEmbeddings(
        model_name=EMBEDDING_MODEL,
        project=settings.gcp_project,
        location=settings.gcp_region,
    )


def similarity_search(query: str, k: int = 10) -> list[Chunk]:
    """Embed ``query`` and return the top-``k`` closest chunks."""
    qvec = _embedder().embed_query(query)
    res = _collection().query(
        query_embeddings=[qvec],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]
    ids = res.get("ids", [[""] * len(docs)])[0]

    out: list[Chunk] = []
    for doc, meta, dist, cid in zip(docs, metas, dists, ids):
        out.append(
            Chunk(
                text=doc,
                doc_name=str(meta.get("doc_name", "")),
                section=str(meta.get("section", "")),
                chunk_index=int(meta.get("chunk_index", 0)),
                distance=float(dist),
                chunk_id=str(cid),
            )
        )
    return out


__all__ = ["Chunk", "similarity_search"]
