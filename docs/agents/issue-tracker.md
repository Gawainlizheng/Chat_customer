# Issue Tracker: GitHub Issues

Issues for this project live in GitHub Issues at [Gawainlizheng/Chat_customer](https://github.com/Gawainlizheng/Chat_customer).

## For agent skills

Skills like `to-issues`, `triage`, `to-prd`, and `qa` use the `gh` CLI to:
- Create issues with `gh issue create`
- Read issues with `gh issue list` and `gh issue view`
- Apply labels and close issues

Ensure you have the `gh` CLI installed and authenticated:
```bash
gh auth login
```

## Workflow

- **Create issues** — `to-issues` skill breaks plans into GitHub issues
- **Triage** — `triage` skill reads incoming issues and applies labels
- **Convert to PRD** — `to-prd` skill publishes context as a GitHub issue
