"""In-session /composio command."""

from __future__ import annotations

import json
import shlex


def handle_composio(raw_args: str) -> str:
    raw = (raw_args or "").strip()
    if not raw or raw in {"help", "-h", "--help"}:
        return (
            "usage: /composio status|connections|connect <toolkit>|search <query>|doctor|login-help"
        )

    try:
        parts = shlex.split(raw)
    except ValueError:
        parts = raw.split()

    cmd = parts[0].lower()
    rest = parts[1:]

    try:
        try:
            from .client import ComposioClient, ComposioClientError
            from .cli import main as cli_main
        except ImportError:
            from client import ComposioClient, ComposioClientError
            from cli import main as cli_main
        import argparse
    except Exception as e:
        return f"composio plugin import failed: {e}"

    client = ComposioClient()
    try:
        if cmd in {"status", "doctor"}:
            st = client.status()
            if cmd == "doctor":
                lines = [
                    f"profile={st.get('profile')} user_id={st.get('user_id')} strategy={st.get('strategy')}",
                    f"configured={st.get('configured')} sdk={st.get('sdk_importable')} yolo={st.get('yolo')}",
                    f"toolkits={st.get('toolkits_allowlist')}",
                    f"message={st.get('message')}",
                ]
                for c in st.get("connections") or []:
                    lines.append(
                        f"- {c.get('toolkit')}: connected={c.get('connected')} account={c.get('account_id')}"
                    )
                return "\n".join(lines)
            return json.dumps(st, indent=2, default=str)

        if cmd in {"connections", "whoami"}:
            return json.dumps(client.list_connections(), indent=2, default=str)

        if cmd == "connect":
            if not rest:
                return "usage: /composio connect <toolkit>"
            out = client.connect(rest[0])
            msg = json.dumps(out, indent=2, default=str)
            if out.get("redirect_url"):
                msg += f"\n\nOpen: {out['redirect_url']}"
            return msg

        if cmd == "search":
            if not rest:
                return "usage: /composio search <query>"
            return json.dumps(client.search(" ".join(rest)), indent=2, default=str)

        if cmd == "login-help":
            ns = argparse.Namespace(composio_command="login-help")
            # reuse text path
            from io import StringIO
            import sys

            buf = StringIO()
            old = sys.stdout
            sys.stdout = buf
            try:
                cli_main(ns)
            finally:
                sys.stdout = old
            return buf.getvalue()

        return f"unknown /composio subcommand: {cmd}"
    except ComposioClientError as e:
        return json.dumps(e.as_dict(), indent=2)
    except Exception as e:
        return f"error: {e}"
