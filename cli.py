"""hermes composio ... CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def setup_parser(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="composio_command")

    sub.add_parser("doctor", help="Check API key, SDK, profile user_id, connections")
    sub.add_parser("status", help="Show connection status JSON")

    p_connect = sub.add_parser("connect", help="Start connect flow for a toolkit")
    p_connect.add_argument("toolkit", help="Toolkit slug (gmail, github, ...)")
    p_connect.add_argument("--callback-url", default=None)

    sub.add_parser("login-help", help="Print simple personal setup instructions")

    p_search = sub.add_parser("search", help="Search tools")
    p_search.add_argument("query")

    p_new = sub.add_parser("new-pack", help="Scaffold a Codex-style skill pack for a toolkit")
    p_new.add_argument("toolkit", help="Toolkit slug (e.g. notion, slack, googlecalendar)")

    parser.set_defaults(func=main)


def main(args: argparse.Namespace) -> int:
    cmd = getattr(args, "composio_command", None) or "doctor"
    if cmd == "login-help":
        print(
            """Personal Composio setup (simple path):

1) Create/get an API key at https://platform.composio.dev
2) Add to Hermes env:
     hermes config set  # or edit ~/.hermes/.env
     COMPOSIO_API_KEY=ck_...
3) Install SDK into Hermes venv if needed:
     ~/.hermes/hermes-agent/venv/bin/pip install 'composio>=0.18'
4) Enable plugin:
     hermes plugins enable composio
5) Connect apps:
     hermes composio connect gmail
     hermes composio connect github
   Open the printed redirect URL, finish OAuth, then:
     hermes composio status
"""
        )
        return 0

    try:
        try:
            from .client import ComposioClient, ComposioClientError
        except ImportError:
            from client import ComposioClient, ComposioClientError
    except Exception as e:
        print(f"Failed importing composio plugin: {e}", file=sys.stderr)
        return 1

    client = ComposioClient()

    try:
        if cmd == "doctor":
            st = client.status()
            print("Composio doctor")
            print(f"  profile:     {st.get('profile')}")
            print(f"  user_id:     {st.get('user_id')}  (strategy={st.get('strategy')})")
            print(f"  configured:  {st.get('configured')}")
            print(f"  sdk:         {st.get('sdk_importable')}")
            print(f"  toolkits:    {', '.join(st.get('toolkits_allowlist') or [])}")
            print(f"  router:      {st.get('router_enabled')}")
            print(f"  yolo:        {st.get('yolo')}")
            print(f"  message:     {st.get('message')}")
            conns = st.get("connections") or []
            if conns:
                print("  connections:")
                for c in conns:
                    print(
                        f"    - {c.get('toolkit')}: connected={c.get('connected')} "
                        f"status={c.get('status')} account={c.get('account_id')}"
                    )
            else:
                print("  connections: (none / unavailable)")
            if not st.get("configured"):
                print("\nRun: hermes composio login-help")
                return 2
            return 0

        if cmd == "status":
            print(json.dumps(client.status(), indent=2, default=str))
            return 0

        if cmd == "connect":
            out = client.connect(args.toolkit, callback_url=getattr(args, "callback_url", None))
            print(json.dumps(out, indent=2, default=str))
            if out.get("redirect_url"):
                print(f"\nOpen: {out['redirect_url']}")
            return 0

        if cmd == "search":
            out = client.search(args.query)
            print(json.dumps(out, indent=2, default=str))
            return 0

        if cmd == "new-pack":
            from .scaffold import scaffold_skill_pack
            out = scaffold_skill_pack(args.toolkit, Path(__file__).parent)
            print(json.dumps(out, indent=2, default=str))
            return 0 if out.get("success") else 1

        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 2
    except ComposioClientError as e:
        print(json.dumps(e.as_dict(), indent=2))
        return 1
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
