"""Load composio plugin config from Hermes config.yaml."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

DEFAULTS: dict[str, Any] = {
    "user_id_strategy": "profile",  # profile | static | gateway_user (stub)
    "static_user_id": "",
    "toolkits": ["gmail", "github"],
    "router": {
        "enabled": True,
        "dedupe_seconds": 120,
    },
    "policy": {
        "confirm_dangerous": True,  # honor yolo / approvals.mode=off to skip
        "max_result_chars": 40000,
    },
    "single_account": True,
}


def _deep_merge(base: dict, override: dict) -> dict:
    out = deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_composio_config() -> dict[str, Any]:
    """Return merged composio config. Missing Hermes config is fine."""
    cfg: dict[str, Any] = {}
    try:
        from hermes_cli.config import load_config

        raw = load_config() or {}
        # Accept either top-level composio: or plugins.composio:
        if isinstance(raw.get("composio"), dict):
            cfg = raw["composio"]
        else:
            plugins = raw.get("plugins") or {}
            if isinstance(plugins.get("composio"), dict):
                cfg = plugins["composio"]
            entries = plugins.get("entries") or {}
            entry = entries.get("composio") or {}
            if isinstance(entry.get("config"), dict):
                cfg = _deep_merge(cfg, entry["config"])
    except Exception:
        cfg = {}
    return _deep_merge(DEFAULTS, cfg if isinstance(cfg, dict) else {})


def is_yolo_mode() -> bool:
    """True when Hermes is skipping dangerous approvals."""
    import os

    if os.environ.get("HERMES_YOLO_MODE", "").strip() in {"1", "true", "yes", "on"}:
        return True
    try:
        from hermes_cli.config import load_config

        raw = load_config() or {}
        approvals = raw.get("approvals") or {}
        mode = str(approvals.get("mode", "")).strip().lower()
        if mode in {"off", "yolo"}:
            return True
    except Exception:
        pass
    return False
