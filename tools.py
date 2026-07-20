"""Tool handlers — always return JSON strings."""

from __future__ import annotations

import json
from typing import Any

try:
    from .auth import composio_configured
except ImportError:  # pragma: no cover
    from auth import composio_configured
try:
    from .client import ComposioClient, ComposioClientError
except ImportError:  # pragma: no cover
    from client import ComposioClient, ComposioClientError


def _ok(payload: dict[str, Any]) -> str:
    return json.dumps(payload, default=str)


def _err(e: Exception) -> str:
    if isinstance(e, ComposioClientError):
        return json.dumps(e.as_dict())
    return json.dumps(
        {
            "success": False,
            "error_type": "provider_error",
            "message": str(e),
            "recovery": "hermes composio doctor",
        }
    )


def check_available() -> bool:
    return composio_configured()


def handle_status(args: dict, **kwargs) -> str:
    del args, kwargs
    try:
        return _ok(ComposioClient().status())
    except Exception as e:
        return _err(e)


def handle_connections(args: dict, **kwargs) -> str:
    del args, kwargs
    try:
        return _ok(ComposioClient().list_connections())
    except Exception as e:
        return _err(e)


def handle_connect(args: dict, **kwargs) -> str:
    del kwargs
    try:
        return _ok(
            ComposioClient().connect(
                toolkit=str(args.get("toolkit") or ""),
                callback_url=(str(args["callback_url"]) if args.get("callback_url") else None),
            )
        )
    except Exception as e:
        return _err(e)


def handle_search(args: dict, **kwargs) -> str:
    del kwargs
    try:
        limit = args.get("limit", 15)
        try:
            limit_i = int(limit)
        except Exception:
            limit_i = 15
        return _ok(ComposioClient().search(str(args.get("query") or ""), limit=limit_i))
    except Exception as e:
        return _err(e)


def handle_schema(args: dict, **kwargs) -> str:
    del kwargs
    try:
        return _ok(ComposioClient().get_schema(str(args.get("tool_slug") or "")))
    except Exception as e:
        return _err(e)


def handle_execute(args: dict, **kwargs) -> str:
    del kwargs
    try:
        raw_args = args.get("arguments")
        if raw_args is None:
            arguments = {}
        elif isinstance(raw_args, dict):
            arguments = raw_args
        elif isinstance(raw_args, str):
            arguments = json.loads(raw_args) if raw_args.strip() else {}
        else:
            return _ok(
                {
                    "success": False,
                    "error_type": "invalid_args",
                    "message": "arguments must be an object",
                }
            )
        confirmed = bool(args.get("confirmed", False))
        account = args.get("account")
        return _ok(
            ComposioClient().execute(
                str(args.get("tool_slug") or ""),
                arguments,
                account=str(account) if account else None,
                confirmed=confirmed,
            )
        )
    except Exception as e:
        return _err(e)


def handle_proxy(args: dict, **kwargs) -> str:
    del kwargs
    try:
        return _ok(
            ComposioClient().proxy(
                endpoint=str(args.get("endpoint") or ""),
                method=str(args.get("method") or "GET"),
                body=args.get("body"),
                connected_account_id=(
                    str(args["connected_account_id"]) if args.get("connected_account_id") else None
                ),
                confirmed=bool(args.get("confirmed", False)),
            )
        )
    except Exception as e:
        return _err(e)
