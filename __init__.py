"""Composio Hermes plugin — meta-tools + Codex-style skill packs."""

from __future__ import annotations

from pathlib import Path

try:
    from . import schemas, handlers as tools
except ImportError:  # pragma: no cover
    import schemas
    # fallback individual
    import importlib
    schemas = importlib.import_module('schemas')
    tools = importlib.import_module('handlers')
try:
    from .hooks import on_pre_llm_call
except ImportError:  # pragma: no cover
    from hooks import on_pre_llm_call
try:
    from .slash import handle_composio
except ImportError:  # pragma: no cover
    from slash import handle_composio


_TOOLS = (
    ("composio_status", schemas.STATUS, tools.handle_status, "📡"),
    ("composio_connections", schemas.CONNECTIONS, tools.handle_connections, "🔗"),
    ("composio_connect", schemas.CONNECT, tools.handle_connect, "🔐"),
    ("composio_search", schemas.SEARCH, tools.handle_search, "🔎"),
    ("composio_schema", schemas.SCHEMA, tools.handle_schema, "🧾"),
    ("composio_execute", schemas.EXECUTE, tools.handle_execute, "⚡"),
    ("composio_proxy", schemas.PROXY, tools.handle_proxy, "⇄"),
)


def register(ctx) -> None:
    for name, schema, handler, emoji in _TOOLS:
        ctx.register_tool(
            name=name,
            toolset="composio",
            schema=schema,
            handler=handler,
            check_fn=tools.check_available,
            requires_env=["COMPOSIO_API_KEY"],
            description=schema.get("description", ""),
            emoji=emoji,
        )

    # Skills (plugin-bundled only)
    skills_dir = Path(__file__).parent / "skills"
    if skills_dir.is_dir():
        for child in sorted(skills_dir.iterdir()):
            skill_md = child / "SKILL.md"
            if child.is_dir() and skill_md.exists():
                # description from frontmatter optional — leave empty
                ctx.register_skill(child.name, skill_md)

    # Keyword router
    ctx.register_hook("pre_llm_call", on_pre_llm_call)

    # Slash command
    ctx.register_command(
        "composio",
        handle_composio,
        description="Composio status/connect/search",
        args_hint="status|connect <toolkit>|search <q>",
    )

    # CLI: hermes composio ...
    try:
        try:
            from .cli import setup_parser, main as cli_main
        except ImportError:
            from cli import setup_parser, main as cli_main

        ctx.register_cli_command(
            name="composio",
            help="Composio connector runtime (status, connect, doctor)",
            setup_fn=setup_parser,
            handler_fn=cli_main,
            description="Manage Composio auth and toolkit connections",
        )
    except Exception:
        # CLI registration is best-effort in constrained hosts
        pass
