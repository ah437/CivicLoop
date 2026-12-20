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

**House rules**

- No secrets, real names, interview notes or addresses in the repo.
- Don't send test requests to a real 311 service.
- Don't use the City's logo or imply the City is involved. [Here's why](docs/brand.md#why-theres-no-city-logo).
- Say what's simulated, and don't claim something works until it's been tested.
- Write for someone who just landed here: plain words, short sentences.
