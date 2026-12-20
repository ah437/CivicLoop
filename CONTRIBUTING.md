# Contributing

1. [Set up](docs/setup.md#run-it-without-docker) a copy, and make a branch.
2. Change one thing. If it changes a rule, change the [decision table](docs/business/decision-tables.md), the code and the test together.
3. Never edit a migration that has run. Add a new one.
4. Run the checks:
   ```bash
   ruff check . && mypy && pytest -m "not slow"
   python scripts/traceability.py && python scripts/check_powerbi.py && python scripts/check_links.py
   ```
5. Open a pull request, and say what you tested.

**House rules**

- Never commit secrets, real names, interview notes or addresses.
- Never send test requests to a real 311 service.
- Do not use the City's logo or suggest that the City is involved.
- Say what is simulated. Do not claim that something works unless it was tested.
- Write for someone who is new here: short sentences, plain words.
