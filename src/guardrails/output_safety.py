"""Output safety helpers used by the graph's ``output_safety_node``.

Two transforms are applied in order to ``final_response`` before it reaches
the user:

  1. PII redaction (SSN, phone, email) via ``pii_detector.redact``.
  2. Raw-SQL strip — if a SELECT…FROM substring leaks into the response
     (it shouldn't, but defense-in-depth), replace it with ``[redacted-sql]``.

The original ``sql_result['sql']`` is intentionally left intact in state so
the UI's "show internals" toggle can still display it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.guardrails.pii_detector import RedactionReport, redact

# Match the smallest SELECT…FROM block we can; ``re.S`` so newlines are matched.
_RAW_SQL_RE = re.compile(r"\bSELECT\b[\s\S]{1,500}?\bFROM\b[\s\S]{1,300}?(?=$|\n|`|\.)", re.IGNORECASE)


@dataclass
class SafetyReport:
    safe_text: str
    pii: RedactionReport
    sql_stripped: int  # number of raw-SQL substrings stripped


def sanitize_response(text: str) -> SafetyReport:
    """Apply PII redaction + raw-SQL strip to a user-facing response."""
    sql_count = 0

    def _sql_repl(_match: re.Match[str]) -> str:
        nonlocal sql_count
        sql_count += 1
        return "[redacted-sql]"

    cleaned_sql = _RAW_SQL_RE.sub(_sql_repl, text)
    pii_report = redact(cleaned_sql)
    return SafetyReport(safe_text=pii_report.redacted_text, pii=pii_report, sql_stripped=sql_count)


__all__ = ["sanitize_response", "SafetyReport"]
