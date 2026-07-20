# Auth and Accounts

## Personal setup

1. Get an API key from https://platform.composio.dev
2. Put `COMPOSIO_API_KEY=...` in `~/.hermes/.env` (or the active profile `.env`)
3. `hermes plugins enable composio`
4. `hermes composio connect gmail` / `github` and open the redirect URL
5. `hermes composio status`

## User id (multi-profile ready)

- Default strategy `profile` → `user_id = hermes-<profile-name>`
- Optional `composio.user_id_strategy: static` + `composio.static_user_id`
- Identity is resolved once via `resolve_user_id()`; connections are per Composio user id
- v1 product assumption: one human user; still safe across Hermes profiles

## Single account (v1)

- One connected account per toolkit
- Do not build multi-account pickers unless the user upgrades the plugin later
- If a toolkit shows disconnected, reconnect rather than guessing account ids
