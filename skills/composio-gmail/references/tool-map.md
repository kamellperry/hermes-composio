# Gmail Tool Map (Composio)

Do not hardcode stale slugs forever. Prefer:

1. `composio_search` with the use case
2. `composio_schema` on the chosen slug
3. `composio_execute`

Logical actions to search for:

| Need | Search query examples |
| --- | --- |
| Search/list messages | "fetch gmail emails query unread" |
| Read message/thread | "get gmail message" / "get gmail thread" |
| Create draft | "create gmail draft" |
| Send | "send gmail email" (dangerous — confirm) |
| Labels | "list gmail labels" / "add gmail label" |
| Modify thread | "archive gmail" / "trash gmail" (dangerous) |

After first successful discovery on a machine, you may reuse exact slugs from prior tool results in the same session.
