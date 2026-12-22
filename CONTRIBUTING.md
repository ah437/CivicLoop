# Contributing

1. [Get it running](docs/getting-started.md#without-docker) locally, then create a branch.
2. Keep each change to one thing. If it touches a business rule, update the [decision table](docs/business/decision-tables.md), the code and the test together.
3. Never edit a migration that's already run. Add a new one.
4. Run the checks:
   ```bash
   ruff check . && mypy && pytest -m "not slow"
   python scripts/traceability.py && python scripts/check_powerbi.py && python scripts/check_links.py
   ```
5. Open a pull request and say what you tested.

## Commits

Messages follow [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): what changed`.

| Type | For |
|---|---|
| `feat` | Something new a user or operator can do |
| `fix` | A defect. Say what went wrong in the body |
| `docs` | Documentation only |
| `refactor`, `perf`, `test` | Code that behaves the same, is faster, or is tested better |
| `style` | Formatting or visual polish with no change in behaviour |
| `build`, `ci`, `chore` | Dependencies, containers, workflows and upkeep |

```
feat(worker): alert when a message has waited ten minutes
fix(servicenow): reject replies with a missing correlation ID
docs(readme): explain Toronto 311 before the problem
```

- **One commit, one change.** Code goes in with its tests and docs. Fold typo fixes and follow-ups into the commit they belong to before you merge.
- **Be specific.** If "update files" or "small fixes" would describe it, the message needs more detail.
- **Start with a verb, lowercase, no full stop**, in about 70 characters. Use the body for the reason, if it isn't obvious.
- **Merge with "Rebase and merge"** when the commits stand on their own, or "Squash and merge" when they don't. That keeps "Merge pull request" commits out of `main`.
- **Don't rewrite `main`.** Earlier commits don't follow this format, and they stay as they are.

## House rules

- No secrets, real names, interview notes or addresses in the repo.
- Don't send test requests to a real 311 service.
- Don't use the City's logo or imply the City is involved. [Here's why](docs/brand.md#why-theres-no-city-logo).
- Say what's simulated, and don't claim something works until it's been tested.
- Write for someone who just found the repo: plain words, short sentences.
