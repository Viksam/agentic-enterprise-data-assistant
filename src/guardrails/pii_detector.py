"""PII regex redaction.

Detects three classes of PII commonly found in healthcare supply chain text and
replaces matches with typed redaction tokens so the original PII never reaches
the end user.

Patterns:
  - SSN (US, dashed): NNN-NN-NNNN
  - Phone (US or E.164): allows ``+1``, optional parens, optional separators
  - Email: standard RFC-ish pattern, tight enough to avoid matching paths

This is applied to outputs only; raw inputs may still legitimately contain
matches (e.g., a supplier contact email in a policy chunk) so the upstream
pipeline keeps the unredacted text in state for trace inspection.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_RE = re.compile(
    r"(?<!\d)"                       # left boundary: no digit just before
    r"(?:\+?1[-.\s]?)?"              # optional country code
    r"\(?\d{3}\)?[-.\s]?"            # area code, parens optional
    r"\d{3}[-.\s]?\d{4}"             # exchange + line
    r"(?!\d)"                        # right boundary: no digit just after
)
_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)


@dataclass
class RedactionReport:
    redacted_text: str
    counts: dict[str, int]  # token type -> number of redactions

    @property
    def any(self) -> bool:
        return any(v > 0 for v in self.counts.values())


def redact(text: str) -> RedactionReport:
    """Return a ``RedactionReport`` with PII replaced by typed tokens."""
    counts = {"SSN": 0, "PHONE": 0, "EMAIL": 0}

    def _repl(kind: str):
        def inner(_match: re.Match[str]) -> str:
            counts[kind] += 1
            return f"[REDACTED-{kind}]"
        return inner

    # Order matters: SSN before phone (NNN-NN-NNNN matches a subset of the
    # phone regex if we ran phone first).
    out = _SSN_RE.sub(_repl("SSN"), text)
    out = _EMAIL_RE.sub(_repl("EMAIL"), out)
    out = _PHONE_RE.sub(_repl("PHONE"), out)
    return RedactionReport(redacted_text=out, counts=counts)


def contains_pii(text: str) -> bool:
    """Quick boolean check (no replacement)."""
    return bool(_SSN_RE.search(text) or _PHONE_RE.search(text) or _EMAIL_RE.search(text))


__all__ = ["redact", "contains_pii", "RedactionReport"]
