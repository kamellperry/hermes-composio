"""Identity + credential resolution (multi-profile ready)."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

try:
    from .config import load_composio_config
except ImportError:  # pragma: no cover
    from config import load_composio_config


def get_hermes_home() -> Path:
    try:
        from hermes_constants import get_hermes_home as _gh

        return Path(_gh())
    except Exception:
        env = os.environ.get("HERMES_HOME")
        if env:
            return Path(env).expanduser()
        return Path.home() / ".hermes"


def get_active_profile_name() -> str:
    """Best-effort active Hermes profile name."""
    # Explicit env used by multi-profile hermes -p
    for key in ("HERMES_PROFILE", "HERMES_ACTIVE_PROFILE"):
        val = os.environ.get(key, "").strip()
        if val:
            return val
    home = get_hermes_home()
    # profiles live under ~/.hermes/profiles/<name>; default profile uses ~/.hermes
    try:
        home_res = home.resolve()
        profiles_root = (Path.home() / ".hermes" / "profiles").resolve()
        if profiles_root in home_res.parents or home_res.parent == profiles_root:
            return home_res.name
    except Exception:
        pass
    # sticky default
    try:
        marker = Path.home() / ".hermes" / "active_profile"
        if marker.exists():
            name = marker.read_text().strip()
            if name:
                return name
    except Exception:
        pass
    return "default"


def _slug(s: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", s.strip())
    s = re.sub(r"-+", "-", s).strip("-_") or "default"
    return s[:64]


def resolve_user_id(cfg: dict[str, Any] | None = None) -> dict[str, str]:
    """Return {user_id, strategy, profile}.

    Strategies:
      - profile (default): hermes-<profile>
      - static: cfg.static_user_id
      - gateway_user: reserved / falls back to profile in v1
    """
    cfg = cfg or load_composio_config()
    strategy = str(cfg.get("user_id_strategy") or "profile").strip().lower()
    profile = get_active_profile_name()

    if strategy == "static":
        uid = str(cfg.get("static_user_id") or "").strip()
        if not uid:
            # fall back rather than hard-fail
            uid = f"hermes-{_slug(profile)}"
            strategy = "profile"
        return {"user_id": uid, "strategy": strategy, "profile": profile}

    if strategy == "gateway_user":
        # v1 stub: same as profile; keep strategy label for future
        return {
            "user_id": f"hermes-{_slug(profile)}",
            "strategy": "gateway_user",
            "profile": profile,
        }

    # profile default
    return {
        "user_id": f"hermes-{_slug(profile)}",
        "strategy": "profile",
        "profile": profile,
    }


def get_api_key() -> str | None:
    key = os.environ.get("COMPOSIO_API_KEY", "").strip()
    return key or None


def composio_configured() -> bool:
    if not get_api_key():
        return False
    try:
        import composio  # noqa: F401

        return True
    except Exception:
        return False


def plugin_state_dir() -> Path:
    """Per-profile plugin state directory."""
    d = get_hermes_home() / "composio"
    d.mkdir(parents=True, exist_ok=True)
    return d
