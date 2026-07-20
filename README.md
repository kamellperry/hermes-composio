# hermes-composio

Composio connector plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent).

Thin stable meta-tools + Codex-style skill packs for **Gmail** and **GitHub**. Adding more apps is a skill-pack + allowlist change, not a new tool surface.

## Install

```bash
# dependency in Hermes venv
~/.hermes/hermes-agent/venv/bin/pip install 'composio>=0.18'

# link or install plugin
ln -sfn /Users/kamell/Documents/Projects/agents/hermes-composio ~/.hermes/plugins/composio
# or: hermes plugins install /Users/kamell/Documents/Projects/agents/hermes-composio

hermes plugins enable composio
```

## Personal login (simple path)

1. Create an API key at [platform.composio.dev](https://platform.composio.dev)
2. Add to `~/.hermes/.env`:

```bash
COMPOSIO_API_KEY=ck_...
```

3. Connect apps:

```bash
hermes composio login-help
hermes composio doctor
hermes composio connect gmail
hermes composio connect github
hermes composio status
```

Open the printed OAuth URL, finish the flow, re-run status.

## Tools

| Tool | Purpose |
|------|---------|
| `composio_status` | auth + profile user_id + connections |
| `composio_connections` | toolkit connection list |
| `composio_connect` | start OAuth/link flow |
| `composio_search` | find tool slugs by use case |
| `composio_schema` | inspect input schema |
| `composio_execute` | run a tool (confirm gate for side effects) |
| `composio_proxy` | authenticated raw API proxy |

## Skills (plugin-bundled)

Load via `skill_view("composio:...")`:

- `composio:composio` — runtime umbrella
- `composio:composio-gmail`
- `composio:composio-gmail-inbox-triage`
- `composio:composio-github`
- `composio:composio-github-pr-triage`

A lightweight `pre_llm_call` keyword router injects short hints when you mention gmail/inbox/github/PRs/etc.

## Config (`~/.hermes/config.yaml`)

```yaml
composio:
  user_id_strategy: profile   # profile | static
  # static_user_id: "my-id"
  toolkits: [gmail, github]
  router:
    enabled: true
  policy:
    confirm_dangerous: true
    max_result_chars: 40000
  single_account: true
```

## Send / dangerous actions

Side-effectful tools need `confirmed=true` after explicit user intent.

**Skip confirms** when Hermes is in yolo mode (`hermes --yolo`, `/yolo`, `HERMES_YOLO_MODE=1`, or `approvals.mode: off`).

## CLI / slash

```bash
hermes composio doctor
hermes composio status
hermes composio connect gmail
hermes composio search "unread gmail"
```

In session: `/composio status|connect gmail|search ...|doctor|login-help`

## Tests

```bash
cd /Users/kamell/Documents/Projects/agents/hermes-composio
PYTHONPATH=. ~/.hermes/hermes-agent/venv/bin/python -m pytest tests/ -q
```

## Adding another toolkit

See `docs/SKILL_AUTHORING.md` and `skills/composio/references/adding-a-toolkit-pack.md`.

## License

MIT
