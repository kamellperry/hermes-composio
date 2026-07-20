# Error Recovery

| error_type | What to do |
| --- | --- |
| not_configured | Ask user to set COMPOSIO_API_KEY; `/composio login-help` |
| not_connected / disconnected toolkit | `composio_connect`, open redirect_url, re-status |
| invalid_args | `composio_schema`, fix args, retry once |
| policy_blocked | Explain confirm/yolo/allowlist; do not bypass quietly |
| provider_error | Show message; avoid tight retry loops; suggest doctor |

Keep recovery instructions short and actionable.
