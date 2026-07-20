# Search → Schema → Execute

1. Write a specific use case for `composio_search` ("fetch unread gmail from last day").
2. Pick one primary slug; avoid executing five candidates.
3. `composio_schema` when required fields are unclear.
4. `composio_execute` with a minimal args object.
5. Summarize with scope ("first page of search results", "latest 10 messages").

If search returns guidance plus tools, follow the guidance. If a slug fails with invalid args, re-fetch schema once, then stop and ask the user rather than thrashing.
