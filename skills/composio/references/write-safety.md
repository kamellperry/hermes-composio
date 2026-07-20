# Write Safety

## Confirm policy

Dangerous families (send, delete, trash, force-push, pay/charge, merge, revoke, empty trash, etc.) require:

- explicit user intent in natural language, and
- `confirmed=true` on `composio_execute` / mutating `composio_proxy`

**Exception:** Hermes yolo mode (`--yolo`, `/yolo`, `HERMES_YOLO_MODE=1`, or `approvals.mode: off`) skips the confirmed gate.

## Defaults

- Email: draft unless user clearly says send
- GitHub: summarize / comment drafts before mutating issues/PRs when ambiguous
- Never claim a send/merge succeeded without a successful tool result
