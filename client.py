"""Composio SDK wrapper — session + tools facade."""

from __future__ import annotations

import json
from typing import Any, Optional

try:
    from .auth import get_api_key, resolve_user_id
except ImportError:  # pragma: no cover
    from auth import get_api_key, resolve_user_id
try:
    from .config import load_composio_config
except ImportError:  # pragma: no cover
    from config import load_composio_config
try:
    from .policy import allowed_toolkits, open_mode, toolkit_allowed
except ImportError:  # pragma: no cover
    from policy import allowed_toolkits, open_mode, toolkit_allowed
try:
    from .redaction import truncate_value
except ImportError:  # pragma: no cover
    from redaction import truncate_value


class ComposioClientError(Exception):
    def __init__(self, message: str, error_type: str = "provider_error", recovery: str = ""):
        super().__init__(message)
        self.error_type = error_type
        self.recovery = recovery
        self.message = message

    def as_dict(self) -> dict[str, Any]:
        return {
            "success": False,
            "error_type": self.error_type,
            "message": self.message,
            "recovery": self.recovery,
        }


def _to_plain(obj: Any) -> Any:
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {str(k): _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_plain(x) for x in obj]
    # pydantic / sdk models
    for attr in ("model_dump", "dict"):
        fn = getattr(obj, attr, None)
        if callable(fn):
            try:
                return _to_plain(fn())
            except Exception:
                pass
    if hasattr(obj, "__dict__"):
        try:
            return _to_plain({k: v for k, v in vars(obj).items() if not k.startswith("_")})
        except Exception:
            pass
    return str(obj)


class ComposioClient:
    def __init__(self, cfg: dict[str, Any] | None = None):
        self.cfg = cfg or load_composio_config()
        self.identity = resolve_user_id(self.cfg)
        self._sdk = None
        self._session = None

    @property
    def user_id(self) -> str:
        return self.identity["user_id"]

    def _require_sdk(self):
        key = get_api_key()
        if not key:
            raise ComposioClientError(
                "COMPOSIO_API_KEY is not set",
                error_type="not_configured",
                recovery="Add COMPOSIO_API_KEY to ~/.hermes/.env (https://platform.composio.dev) then restart Hermes.",
            )
        if self._sdk is None:
            try:
                from composio import Composio
            except ImportError as e:
                raise ComposioClientError(
                    f"composio package not installed: {e}",
                    error_type="not_configured",
                    recovery="pip install 'composio>=0.18' into the Hermes venv",
                ) from e
            self._sdk = Composio(api_key=key)
        return self._sdk

    def _session_kwargs(self) -> dict[str, Any]:
        tks = allowed_toolkits(self.cfg)
        kwargs: dict[str, Any] = {
            "user_id": self.user_id,
            "manage_connections": True,
            # v1 single-account mode
            "multi_account": {"enable": False},
        }
        if not open_mode(self.cfg):
            # Pin session to allowlisted toolkits; in open mode leave it unset
            # so any Composio toolkit can be connected/executed.
            kwargs["toolkits"] = tks
        return kwargs

    def get_session(self, force_new: bool = False):
        if self._session is not None and not force_new:
            return self._session
        sdk = self._require_sdk()
        try:
            self._session = sdk.sessions.create(**self._session_kwargs())
        except TypeError:
            # older/newer signature drift — try minimal
            self._session = sdk.sessions.create(user_id=self.user_id, toolkits=allowed_toolkits(self.cfg))
        except Exception as e:
            raise ComposioClientError(
                f"Failed to create Composio session: {e}",
                error_type="provider_error",
                recovery="Check COMPOSIO_API_KEY and network access to Composio.",
            ) from e
        return self._session

    def status(self) -> dict[str, Any]:
        identity = self.identity
        base = {
            "success": True,
            "configured": bool(get_api_key()),
            "sdk_importable": True,
            "user_id": identity["user_id"],
            "strategy": identity["strategy"],
            "profile": identity["profile"],
            "toolkits_allowlist": allowed_toolkits(self.cfg),
            "router_enabled": bool((self.cfg.get("router") or {}).get("enabled", True)),
            "single_account": bool(self.cfg.get("single_account", True)),
            "yolo": False,
        }
        try:
            try:
                from .config import is_yolo_mode
            except ImportError:
                from config import is_yolo_mode

            base["yolo"] = is_yolo_mode()
        except Exception:
            pass

        if not get_api_key():
            base["configured"] = False
            base["connections"] = []
            base["message"] = "COMPOSIO_API_KEY missing"
            return base

        try:
            import composio  # noqa: F401
        except Exception as e:
            base["sdk_importable"] = False
            base["message"] = f"composio import failed: {e}"
            return base

        try:
            connections = self.list_connections()
            base["connections"] = connections.get("items", [])
            base["message"] = "ok"
        except ComposioClientError as e:
            base["message"] = e.message
            base["connections"] = []
            base["error_type"] = e.error_type
        except Exception as e:
            base["message"] = str(e)
            base["connections"] = []
        return base

    def list_connections(self) -> dict[str, Any]:
        session = self.get_session()
        try:
            if open_mode(self.cfg):
                details = session.toolkits(limit=50)
            else:
                details = session.toolkits(toolkits=allowed_toolkits(self.cfg), limit=50)
        except Exception as e:
            raise ComposioClientError(
                f"Failed listing toolkit connections: {e}",
                error_type="provider_error",
                recovery="Run hermes composio doctor and reconnect toolkits.",
            ) from e

        items = []
        raw_items = getattr(details, "items", None) or []
        for it in raw_items:
            plain = _to_plain(it)
            slug = plain.get("slug") if isinstance(plain, dict) else getattr(it, "slug", None)
            name = plain.get("name") if isinstance(plain, dict) else getattr(it, "name", None)
            conn = plain.get("connection") if isinstance(plain, dict) else None
            active = False
            account_id = None
            status = None
            if isinstance(conn, dict):
                active = bool(conn.get("is_active"))
                ca = conn.get("connected_account") or {}
                if isinstance(ca, dict):
                    account_id = ca.get("id")
                    status = ca.get("status")
            items.append(
                {
                    "toolkit": slug,
                    "name": name,
                    "connected": active,
                    "account_id": account_id,
                    "status": status,
                }
            )
        return {"success": True, "items": items, "user_id": self.user_id}

    def connect(self, toolkit: str, callback_url: str | None = None) -> dict[str, Any]:
        toolkit = (toolkit or "").strip().lower()
        if not toolkit_allowed(toolkit, self.cfg):
            raise ComposioClientError(
                f"Toolkit {toolkit!r} is not in the allowlist {allowed_toolkits(self.cfg)}",
                error_type="policy_blocked",
                recovery=(
                    "Add the slug under composio.toolkits in config.yaml, or set "
                    "composio.toolkits: ['*'] for open mode (any Composio toolkit)."
                ),
            )
        session = self.get_session()
        try:
            if callback_url:
                req = session.authorize(toolkit, callback_url=callback_url)
            else:
                req = session.authorize(toolkit)
        except Exception as e:
            raise ComposioClientError(
                f"Failed to start connect flow for {toolkit}: {e}",
                error_type="provider_error",
                recovery="Verify the toolkit slug and API key permissions.",
            ) from e

        redirect = getattr(req, "redirect_url", None) or getattr(req, "redirectUrl", None)
        conn_id = getattr(req, "id", None)
        status = getattr(req, "status", None)
        return {
            "success": True,
            "toolkit": toolkit,
            "connection_id": conn_id,
            "status": status,
            "redirect_url": redirect,
            "message": (
                f"Open redirect_url to connect {toolkit}, then re-run composio_status."
                if redirect
                else f"Connect flow started for {toolkit}."
            ),
            "user_id": self.user_id,
        }

    def search(self, query: str, limit: int = 15) -> dict[str, Any]:
        query = (query or "").strip()
        if not query:
            raise ComposioClientError("query is required", error_type="invalid_args")
        session = self.get_session()
        try:
            result = session.search(query=query)
        except Exception as e:
            # fallback to tools.get_raw_composio_tools search
            try:
                sdk = self._require_sdk()
                tools = sdk.tools.get_raw_composio_tools(
                    search=query,
                    toolkits=allowed_toolkits(self.cfg),
                    limit=limit,
                )
                items = []
                for t in tools[:limit]:
                    plain = _to_plain(t)
                    items.append(
                        {
                            "slug": plain.get("slug") if isinstance(plain, dict) else getattr(t, "slug", None),
                            "name": plain.get("name") if isinstance(plain, dict) else getattr(t, "name", None),
                            "description": (
                                plain.get("description")
                                if isinstance(plain, dict)
                                else getattr(t, "description", None)
                            ),
                            "toolkit": (
                                (plain.get("toolkit") or {}).get("slug")
                                if isinstance(plain, dict) and isinstance(plain.get("toolkit"), dict)
                                else None
                            ),
                        }
                    )
                return {"success": True, "query": query, "items": items, "source": "tools.search"}
            except Exception as e2:
                raise ComposioClientError(
                    f"Search failed: {e}; fallback failed: {e2}",
                    error_type="provider_error",
                ) from e2

        plain = _to_plain(result)
        max_chars = int((self.cfg.get("policy") or {}).get("max_result_chars") or 40000)
        return {
            "success": True,
            "query": query,
            "result": truncate_value(plain, max_chars),
            "source": "session.search",
            "hint": "Load composio:composio-gmail or composio:composio-github before non-trivial app work.",
        }

    def get_schema(self, tool_slug: str) -> dict[str, Any]:
        tool_slug = (tool_slug or "").strip()
        if not tool_slug:
            raise ComposioClientError("tool_slug is required", error_type="invalid_args")
        sdk = self._require_sdk()
        try:
            tool = sdk.tools.get_raw_composio_tool_by_slug(tool_slug)
        except Exception as e:
            raise ComposioClientError(
                f"Schema lookup failed for {tool_slug}: {e}",
                error_type="provider_error",
                recovery="composio_search for the right slug, then retry.",
            ) from e
        plain = _to_plain(tool)
        max_chars = int((self.cfg.get("policy") or {}).get("max_result_chars") or 40000)
        return {
            "success": True,
            "tool_slug": tool_slug,
            "schema": truncate_value(plain, max_chars),
        }

    def execute(
        self,
        tool_slug: str,
        arguments: dict[str, Any] | None = None,
        *,
        account: str | None = None,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        try:
            from .policy import check_execute_policy, slug_toolkit_hint, toolkit_allowed
        except ImportError:
            from policy import check_execute_policy, slug_toolkit_hint, toolkit_allowed

        tool_slug = (tool_slug or "").strip()
        if not tool_slug:
            raise ComposioClientError("tool_slug is required", error_type="invalid_args")

        hint = slug_toolkit_hint(tool_slug)
        if hint and not toolkit_allowed(hint, self.cfg):
            # some slugs don't match toolkit prefix; only hard-block clear mismatches
            if hint in {"gmail", "github", "googlecalendar", "slack", "stripe", "notion"}:
                raise ComposioClientError(
                    f"Toolkit {hint!r} inferred from slug is not allowlisted",
                    error_type="policy_blocked",
                    recovery=f"Allowlisted toolkits: {allowed_toolkits(self.cfg)}",
                )

        gate = check_execute_policy(tool_slug, confirmed=confirmed, cfg=self.cfg)
        if not gate["ok"]:
            raise ComposioClientError(
                gate["reason"],
                error_type="policy_blocked",
                recovery="Set confirmed=true after explicit user intent, or enable yolo.",
            )

        session = self.get_session()
        args = arguments if isinstance(arguments, dict) else {}
        try:
            if account:
                result = session.execute(tool_slug, arguments=args, account=account)
            else:
                result = session.execute(tool_slug, arguments=args)
        except Exception as e:
            raise ComposioClientError(
                f"Execute failed for {tool_slug}: {e}",
                error_type="provider_error",
                recovery="composio_schema for required args; composio_connect if not_connected.",
            ) from e

        plain = _to_plain(result)
        max_chars = int((self.cfg.get("policy") or {}).get("max_result_chars") or 40000)
        data = truncate_value(plain, max_chars)
        err = None
        if isinstance(plain, dict):
            err = plain.get("error")
        return {
            "success": err in (None, "", False),
            "tool": tool_slug,
            "toolkit_hint": hint,
            "account": account,
            "classification": gate.get("classification"),
            "data": data,
            "error": err,
            "user_id": self.user_id,
        }

    def proxy(
        self,
        endpoint: str,
        method: str = "GET",
        *,
        body: Any = None,
        connected_account_id: str | None = None,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        method = (method or "GET").upper()
        if method in {"POST", "PUT", "PATCH", "DELETE"} and not confirmed:
            try:
                from .config import is_yolo_mode
            except ImportError:
                from config import is_yolo_mode

            if not is_yolo_mode():
                raise ComposioClientError(
                    f"Proxy {method} requires confirmed=true (or yolo mode)",
                    error_type="policy_blocked",
                    recovery="Confirm with the user, then retry with confirmed=true.",
                )
        sdk = self._require_sdk()
        try:
            resp = sdk.tools.proxy(
                endpoint=endpoint,
                method=method,  # type: ignore[arg-type]
                body=body,
                connected_account_id=connected_account_id,
            )
        except Exception as e:
            raise ComposioClientError(f"Proxy failed: {e}", error_type="provider_error") from e
        plain = _to_plain(resp)
        max_chars = int((self.cfg.get("policy") or {}).get("max_result_chars") or 40000)
        return {"success": True, "result": truncate_value(plain, max_chars)}


def get_client() -> ComposioClient:
    return ComposioClient()
