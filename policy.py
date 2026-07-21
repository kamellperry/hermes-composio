"""Allowlists and dangerous-action gates."""

from __future__ import annotations

import re
from typing import Any

try:
    from .config import is_yolo_mode, load_composio_config
except ImportError:  # pragma: no cover
    from config import is_yolo_mode, load_composio_config

# Ship Gmail + GitHub first; empty allowlist means "use configured toolkits only".
DEFAULT_TOOLKITS = ("gmail", "github")

_DANGEROUS_SLUG_RE = re.compile(
    r"(?i)("
    r"SEND|DELETE|REMOVE|DESTROY|DROP|REVOKE|CANCEL_SUBSCRIPTION|"
    r"TRANSFER|PAY|PURCHASE|CHARGE|REFUND|MERGE|FORCE_PUSH|ARCHIVE|"
    r"TRASH|EMPTY|UNSUBSCRIBE|CREATE_ISSUE_COMMENT"  # comments ok actually
    r")"
)

# More precise dangerous families for execute confirmation
_DANGEROUS_PATTERNS = [
    re.compile(p, re.I)
    for p in [
        r"_SEND_",
        r"SEND_EMAIL",
        r"SEND_MESSAGE",
        r"DELETE_",
        r"_DELETE",
        r"REMOVE_",
        r"TRASH",
        r"DESTROY",
        r"DROP_",
        r"FORCE_PUSH",
        r"MERGE_PULL",
        r"CLOSE_ISSUE",
        r"CREATE_PAYMENT",
        r"CHARGE",
        r"PAY_",
        r"PURCHASE",
        r"TRANSFER_MONEY",
        r"REVOKE",
        r"EMPTY_TRASH",
    ]
]

# Safe-ish mutations that still need confirm unless yolo — keep with dangerous
# Archive/label changes are medium; treat label modify as confirm too
_MEDIUM_PATTERNS = [
    re.compile(p, re.I)
    for p in [
        r"ADD_LABEL",
        r"REMOVE_LABEL",
        r"MODIFY_THREAD",
        r"ARCHIVE",
        r"CREATE_DRAFT",  # draft is usually ok; leave unconfirmed
    ]
]


def allowed_toolkits(cfg: dict[str, Any] | None = None) -> list[str]:
    cfg = cfg or load_composio_config()
    tks = cfg.get("toolkits") or list(DEFAULT_TOOLKITS)
    if not isinstance(tks, list):
        tks = list(DEFAULT_TOOLKITS)
    return [str(t).strip().lower() for t in tks if str(t).strip()]


def open_mode(cfg: dict[str, Any] | None = None) -> bool:
    """True when the allowlist contains '*' — connect/execute any Composio toolkit."""
    return "*" in allowed_toolkits(cfg)


def toolkit_allowed(toolkit: str, cfg: dict[str, Any] | None = None) -> bool:
    tk = (toolkit or "").strip().lower()
    if not tk:
        return False
    if open_mode(cfg):
        return True
    return tk in set(allowed_toolkits(cfg))


def classify_tool(slug: str) -> str:
    """Return 'dangerous' | 'normal'."""
    s = slug or ""
    for pat in _DANGEROUS_PATTERNS:
        if pat.search(s):
            # drafts are normal
            if re.search(r"CREATE_DRAFT|SAVE_DRAFT", s, re.I):
                return "normal"
            return "dangerous"
    return "normal"


def check_execute_policy(
    slug: str,
    *,
    confirmed: bool = False,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return {ok, reason?, requires_confirmation?, classification}."""
    cfg = cfg or load_composio_config()
    classification = classify_tool(slug)
    policy = cfg.get("policy") or {}
    confirm = bool(policy.get("confirm_dangerous", True))

    if classification == "dangerous" and confirm and not confirmed and not is_yolo_mode():
        return {
            "ok": False,
            "classification": classification,
            "requires_confirmation": True,
            "reason": (
                f"Tool {slug!r} looks side-effectful. Re-call composio_execute with "
                "confirmed=true after the user explicitly asked to perform this action, "
                "or enable yolo / approvals.mode=off to skip confirms."
            ),
        }
    return {
        "ok": True,
        "classification": classification,
        "requires_confirmation": False,
    }


def slug_toolkit_hint(slug: str) -> str | None:
    """Best-effort toolkit prefix from TOOLKIT_ACTION slugs."""
    if not slug or "_" not in slug:
        return None
    return slug.split("_", 1)[0].lower()
