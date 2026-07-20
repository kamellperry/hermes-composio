# GitHub Tool Map (Composio)

Discover slugs live:

```
composio_search "list pull requests for a repository"
composio_search "get issue details"
composio_search "create issue comment"
```

Then `composio_schema` + `composio_execute`.

Local gaps (use shell tools, not Composio):

- `gh auth status`
- `gh pr view --json ...` for current branch PR discovery
- `gh run list` / `gh run view --log`
- `git status`, `git diff`, commit, push
