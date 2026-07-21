"""Lightweight keyword router for plugin-bundled skills."""

from __future__ import annotations

import time
from typing import Any

try:
    from .config import load_composio_config
except ImportError:  # pragma: no cover
    from config import load_composio_config

# session_id -> (last_key, timestamp)
_LAST_INJECT: dict[str, tuple[str, float]] = {}

# toolkit/intent -> skill hints
_RULES: list[tuple[tuple[str, ...], str, list[str]]] = [
    (
        ("gmail", "inbox", "email", "e-mail", "unread mail", "mail thread", "draft a reply"),
        "gmail",
        ["composio:composio-gmail", "composio:composio-gmail-inbox-triage"],
    ),
    (
        ("github", "pull request", " pull ", " pr ", "repo issue", "gh pr", "code review comments"),
        "github",
        ["composio:composio-github", "composio:composio-github-pr-triage"],
    ),
    (
        ("composio", "connected apps", "connect gmail", "connect github", "oauth toolkit"),
        "runtime",
        ["composio:composio"],
    ),
]

_BUILTIN_LABELS = {label for _, label, _ in _RULES}


def _dynamic_rules(cfg: dict[str, Any]) -> list[tuple[tuple[str, ...], str, list[str]]]:
    """Auto-generate rules for allowlisted toolkits beyond the built-ins.

    Any slug in composio.toolkits that isn't gmail/github gets a rule:
    keyword = the slug itself, hint = the (possibly not-yet-authored) skill
    composio:composio-<slug>. In open mode ('*') nothing can be enumerated,
    so only the built-in rules apply.
    """
    try:
        from .policy import allowed_toolkits
    except ImportError:  # pragma: no cover
        from policy import allowed_toolkits

    rules: list[tuple[tuple[str, ...], str, list[str]]] = []
    for tk in allowed_toolkits(cfg):
        if tk == "*" or tk in _BUILTIN_LABELS:
            continue
        rules.append(((tk,), tk, [f"composio:composio-{tk}"]))
    return rules


def _all_rules(cfg: dict[str, Any]) -> list[tuple[tuple[str, ...], str, list[str]]]:
    return _RULES + _dynamic_rules(cfg)


def _normalize(text: str) -> str:
    return f" {text.lower()} "


def match_router(user_message: str, cfg: dict[str, Any] | None = None) -> dict[str, Any] | None:
    text = _normalize(user_message or "")
    if not text.strip():
        return None
    cfg = cfg or load_composio_config()
    hits: list[str] = []
    labels: list[str] = []
    for keywords, label, skills in _all_rules(cfg):
        if any(k in text for k in keywords):
            labels.append(label)
            for s in skills:
                if s not in hits:
                    hits.append(s)
    if not hits:
        return None
    if "composio:composio" not in hits:
        hits.insert(0, "composio:composio")
    return {"labels": labels, "skills": hits}


def build_context(match: dict[str, Any]) -> str:
    skills = ", ".join(match.get("skills") or [])
    labels = ", ".join(match.get("labels") or [])
    return (
        "[composio router] Connected-app request detected"
        + (f" ({labels})" if labels else "")
        + ". Load skill_view for: "
        + skills
        + ". Then use composio_status → composio_search → composio_schema → composio_execute. "
        "Draft before send; dangerous executes need confirmed=true unless yolo."
    )


def on_pre_llm_call(**kwargs: Any) -> dict[str, str] | None:
    cfg = load_composio_config()
    router = cfg.get("router") or {}
    if not bool(router.get("enabled", True)):
        return None

    user_message = kwargs.get("user_message") or ""
    if not user_message:
        # try conversation_history last user
        hist = kwargs.get("conversation_history") or kwargs.get("messages") or []
        if isinstance(hist, list):
            for msg in reversed(hist):
                if isinstance(msg, dict) and msg.get("role") == "user":
                    content = msg.get("content")
                    if isinstance(content, str):
                        user_message = content
                    elif isinstance(content, list):
                        parts = []
                        for p in content:
                            if isinstance(p, dict) and p.get("type") in (None, "text"):
                                parts.append(str(p.get("text") or ""))
                        user_message = "\n".join(parts)
                    break

    match = match_router(str(user_message), cfg=cfg)
    if not match:
        return None

    session_id = str(kwargs.get("session_id") or kwargs.get("task_id") or "default")
    key = "|".join(match["skills"])
    now = time.time()
    dedupe = float(router.get("dedupe_seconds") or 120)
    prev = _LAST_INJECT.get(session_id)
    if prev and prev[0] == key and (now - prev[1]) < dedupe:
        return None
    _LAST_INJECT[session_id] = (key, now)
    return {"context": build_context(match)}
