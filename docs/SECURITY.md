# Security

- API key only in `.env` (`COMPOSIO_API_KEY`)
- Results truncated + light secret redaction
- Dangerous tool slug families gated
- Single-account v1 reduces cross-account footguns
- Do not log full email bodies at info level in CLI doctor
