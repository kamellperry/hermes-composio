# Changelog

All notable changes to this project are documented here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/) — `plugin.yaml` and `pyproject.toml` are bumped together, git tags are `vX.Y.Z`.

Bump rule: new toolkit packs or behavior changes = minor, fixes = patch, breaking config/policy changes = major.

## [0.2.0] - 2026-07-21

### Added
- Open mode: `composio.toolkits: ['*']` connects and executes any Composio toolkit without pinning the session.
- Router auto-discovery: any slug in `composio.toolkits` (beyond built-in gmail/github) auto-generates a keyword rule hinting `composio:composio-<slug>`.
- `hermes composio new-pack <toolkit>` — scaffolds a Codex-style skill pack (umbrella SKILL.md + tool-map reference) with FILL markers.
- CHANGELOG + SemVer policy.

## [0.1.0] - 2026-07-20

### Added
- Initial release: 7 meta-tools (status, connections, connect, search, schema, execute, proxy).
- Profile-aware user_id (`profile` default, `static` override).
- `pre_llm_call` keyword router with session dedupe.
- Confirm-unless-yolo dangerous execute policy.
- Codex-style skill packs: composio umbrella, Gmail (+ inbox triage), GitHub (+ PR triage).
- `/composio` slash command, `hermes composio` CLI.
