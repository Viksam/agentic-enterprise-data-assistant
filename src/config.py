"""Environment-driven runtime configuration.

Loaded once at import; downstream modules import the `settings` object.
Constants that don't depend on env (table allow-list, model IDs, thresholds)
live as module-level constants below.
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Read from .env / process env. Field names mirror .env keys."""

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # GCP
    gcp_project: str = Field(default="bdc-trainings")
    gcp_region: str = Field(default="us-central1")

    # BigQuery
    bq_dataset: str = Field(default="medsupply_ops_dev")
    bq_location: str = Field(default="us-central1")

    # Langfuse
    langfuse_public_key: str = Field(default="")
    langfuse_secret_key: str = Field(default="")
    langfuse_host: str = Field(default="http://localhost:3000")

    # ChromaDB
    chroma_persist_dir: str = Field(default=str(REPO_ROOT / "chroma_db"))
    chroma_collection: str = Field(default="policy_docs")

    # Runtime knobs (overridable via env)
    sql_default_row_limit: int = Field(default=500)
    sql_timeout_s: int = Field(default=30)
    router_confidence_threshold: float = Field(default=0.7)
    rag_retrieve_k: int = Field(default=10)
    rag_top_k: int = Field(default=5)


settings = Settings()


# ----- Constants (not env-driven) --------------------------------------

#: BigQuery tables the SQL agent is allowed to read from.
ALLOW_TABLES: frozenset[str] = frozenset({"orders", "suppliers", "inventory_snapshots"})

#: Vertex AI model IDs (kept stable across the codebase).
GEMINI_FLASH_MODEL = "gemini-2.5-flash"
GEMINI_PRO_MODEL = "gemini-2.5-pro"
EMBEDDING_MODEL = "text-embedding-005"

#: Cross-encoder for RAG reranking.
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

#: Intent labels emitted by the router agent.
IntentLiteral = Literal["SQL", "RAG", "HYBRID", "CLARIFY", "OFF_TOPIC"]

#: Chunking parameters for KB ingestion (token-aware via tiktoken).
KB_CHUNK_SIZE = 400
KB_CHUNK_OVERLAP = 50


def fully_qualified(table: str) -> str:
    """Return the fully-qualified BigQuery table reference."""
    return f"{settings.gcp_project}.{settings.bq_dataset}.{table}"


__all__ = [
    "settings",
    "ALLOW_TABLES",
    "GEMINI_FLASH_MODEL",
    "GEMINI_PRO_MODEL",
    "EMBEDDING_MODEL",
    "RERANKER_MODEL",
    "IntentLiteral",
    "KB_CHUNK_SIZE",
    "KB_CHUNK_OVERLAP",
    "fully_qualified",
]
