# Hybrid Connector + gh

1. If the user names `owner/repo` or a GitHub URL, use that.
2. If they say "this branch" / "current PR", resolve local git remote + branch, then `gh pr view` as needed.
3. Prefer Composio for structured multi-item triage when connected.
4. Prefer `gh` for Actions logs and branch-linked PR identity.
5. Say which source you used.
