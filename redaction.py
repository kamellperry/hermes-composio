"""Truncate and lightly redact tool results."""

from __future__ import annotations

import json
import re
from typing import Any

_SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|refresh[_-]?token|password|secret|authorization)"
    r"([\"']?\s*[:=]\s*[\"']?)([^\s,\"']{8,})"
)
_BEARER_RE = re.compile(r"(?i)bearer\s+[a-z0-9\-\._~\+\/]+=*")


def redact_text(text: str) -> str:
    text = _BEARER_RE.sub("Bearer [REDACTED]", text)
    text = _SECRET_RE.sub(r"\1\2[REDACTED]", text)
    return text


def truncate_value(value: Any, max_chars: int) -> Any:
    try:
        raw = json.dumps(value, default=str)
    except Exception:
        raw = str(value)
    raw = redact_text(raw)
    if len(raw) <= max_chars:
        try:
            return json.loads(raw)
        except Exception:
            return raw
    # Prefer returning a truncated string envelope
    return {
        "truncated": True,
        "max_chars": max_chars,
        "preview": raw[: max(0, max_chars - 80)] + "…",
        "original_chars": len(raw),
    }
