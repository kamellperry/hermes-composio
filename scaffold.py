"""Scaffold a Codex-style skill pack for a new Composio toolkit."""

from __future__ import annotations

import re
from pathlib import Path

_UMBRELLA = '''---
name: composio-{slug}
description: Work with {title} through Composio-connected {title}. Use when the user wants to read, search, summarize, draft, or act in {title} — discover the right tool with composio_search, confirm before side effects.
---

# {title} via Composio

## Overview

Umbrella entrypoint for {title} work through the Composio meta-runtime
(`composio_*` tools). Capability comes from `composio_search` → `composio_schema`
→ `composio_execute`, not from hardcoded endpoints.

<!-- FILL: one paragraph — what this pack is great at. See skills/composio-gmail. -->

## Preferred Deliverables

<!-- FILL: 2-4 concrete deliverables, e.g. "thread briefs", "ready-to-send drafts" -->

- Clear summaries with scope and confidence
- Drafts before sends; explicit confirmation before side effects

## Workflow Skills

<!-- FILL or delete: specialist packs, e.g. ../composio-gmail-inbox-triage -->

| Workflow | Skill |
| --- | --- |
| (none yet) | — |

## Reference Notes

| Task | Reference |
| --- | --- |
| Tool slug discovery + map | [references/tool-map.md](./references/tool-map.md) |

## Default Workflow

1. `composio_status` if {title} connection is uncertain.
2. `composio_connect {slug}` if disconnected — user opens the redirect URL.
3. `composio_search` with a concrete use case; pick ONE primary slug.
4. `composio_schema` when required args are unclear.
5. `composio_execute` with a minimal args object.
6. Summarize with scope; only mutate with explicit user intent + `confirmed=true` (unless yolo).

## Write Safety

- Read and draft by default.
- Send/delete/modify-class actions need explicit user intent + `confirmed=true`, unless Hermes yolo / approvals.mode=off.
- Restate the exact target before mutations.
- Never invent destructive args — fetch the schema.

## Output Conventions

<!-- FILL: app-specific output rules -->

- Lead with the answer, then evidence.
- State which slug + account produced the result when useful.

## Example Requests

<!-- FILL: 3-5 realistic user prompts -->

- "What can you do with my {title}?"

## Light Fallback

If {title} is disconnected, run `composio_connect {slug}` (or `/composio connect {slug}`) and have the user finish the OAuth redirect.
'''

_TOOL_MAP = '''# {title} Tool Map (Composio)

Discover slugs live — do not hardcode:

```
composio_search "<most common {title} action>"
composio_schema <slug>
composio_execute <slug> with minimal args
```

## Logical actions to search for

| Need | Search query examples | Dangerous? |
| --- | --- | --- |
| Read/list | "list {slug} items" | no |
| Create/draft | "create {slug} draft" | no |
| Send/delete/modify | "send {slug}" / "delete {slug}" | yes — confirm |

After first successful discovery in a session, reuse the exact slug from the tool result.
'''


def scaffold_skill_pack(slug: str, plugin_root: Path) -> dict:
    slug = re.sub(r"[^a-z0-9-]+", "-", (slug or "").strip().lower()).strip("-")
    if not slug:
        return {"success": False, "error": "empty/invalid toolkit slug"}
    title = slug.replace("-", " ").title()

    pack = Path(plugin_root) / "skills" / f"composio-{slug}"
    targets = {
        pack / "SKILL.md": _UMBRELLA.format(slug=slug, title=title),
        pack / "references" / "tool-map.md": _TOOL_MAP.format(slug=slug, title=title),
    }
    created: list[str] = []
    for path, content in targets.items():
        if path.exists():
            return {
                "success": False,
                "error": f"{path} already exists — not overwriting. Edit it directly.",
            }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        created.append(str(path.relative_to(plugin_root)))

    return {
        "success": True,
        "slug": slug,
        "created": created,
        "next_steps": [
            f"Add '{slug}' to composio.toolkits in ~/.hermes/config.yaml (or use '*')",
            f"hermes composio connect {slug} — finish the OAuth redirect",
            "Edit the SKILL.md FILL markers after doing a few real tasks "
            "(have an agent codify what worked, Codex-style)",
            f"Router auto-hints composio:composio-{slug} when '{slug}' is mentioned "
            "once it's in the allowlist",
        ],
    }
