"""Langfuse v2 wiring.

Provides:
- ``observe`` decorator (re-exported) for tracing arbitrary functions
- ``get_langfuse_client()`` singleton
- ``get_langfuse_callback_handler()`` for graph-level callback tracing
- ``trace_url(trace_id)`` helper for building UI links
"""
from __future__ import annotations

import os
from functools import lru_cache

from src.config import settings

# Langfuse's @observe decorator reads keys directly from os.environ at import
# time of its context module — push our settings back into env so the decorator
# is wired without each caller having to set env vars manually.
os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.langfuse_public_key)
os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.langfuse_secret_key)
os.environ.setdefault("LANGFUSE_HOST", settings.langfuse_host)

from langfuse import Langfuse  # noqa: E402
from langfuse.callback import CallbackHandler  # noqa: E402
from langfuse.decorators import langfuse_context, observe  # noqa: E402


@lru_cache(maxsize=1)
def get_langfuse_client() -> Langfuse:
    """Return a process-wide Langfuse client (cached)."""
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
    )


def get_langfuse_callback_handler() -> CallbackHandler:
    """Return a Langfuse CallbackHandler to pass via ``config['callbacks']``."""
    return CallbackHandler(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_host,
    )


def trace_url(trace_id: str) -> str:
    """Build a clickable Langfuse UI URL for a given trace id."""
    base = settings.langfuse_host.rstrip("/")
    return f"{base}/trace/{trace_id}"


__all__ = [
    "observe",
    "langfuse_context",
    "get_langfuse_client",
    "get_langfuse_callback_handler",
    "trace_url",
]
