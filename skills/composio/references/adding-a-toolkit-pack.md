# Adding a Toolkit Pack

1. Add the toolkit slug to `composio.toolkits` in Hermes config (default already has gmail, github).
2. Create `skills/composio-<toolkit>/SKILL.md` with Codex-quality sections:
   - trigger-rich description
   - preferred deliverables
   - ordered tool strategy using composio_search/execute
   - write safety
   - output conventions
   - references/ for deep workflows
3. Optional specialist skill: `composio-<toolkit>-<workflow>/SKILL.md`
4. Add keyword triggers in `hooks.py` `_RULES`
5. Add a tool-map reference once real slugs are known from `composio_search`
6. Ship evals under `evals/<toolkit>.json`

Do **not** register per-app native tools in the plugin runtime. Keep the meta-tool surface stable.
