# Pasted Gmail Links

Gmail web URLs are browser navigation links, not a guaranteed API id format.

## Supported attempt (best-effort)

Only for HTTPS `mail.google.com` mailbox fragment shapes with a single opaque token after a known view (`inbox`, `all`, `sent`, ...).

1. Extract the token (ignore `?attachment_id=` suffixes).
2. Try exact message read via the best matching Composio slug from search/schema.
3. If invalid/not found, retry once as thread id if the tool supports id type.
4. Do **not** broaden into mailbox-wide fuzzy search loops.

`/u/<n>/` is a browser account slot, not a Composio account selector. Use the connected account; report mismatch if needed.

## Unsupported

Search routes, settings, compose links, lookalike hosts → fail fast and ask for sender/subject/date, Message-ID, or pasted text.
