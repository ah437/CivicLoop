# Technical decisions

Each entry says what was chosen, what it costs, and what would change the decision.

| # | Decision | Instead of | Why | Cost | Change it when |
|---|---|---|---|---|---|
| 1 | Save incoming and outgoing messages in the same transaction as the request (inbox and outbox) | Calling the other system while handling the request | Without it, a crash between "saved" and "sent" loses an update. [The failure test](testing.md#the-main-promise) shows the difference | The worker asks the database for work 4 times a second | Never, for this problem |
| 2 | Use PostgreSQL as the queue | Azure Service Bus or RabbitMQ | A separate queue cannot share a transaction with the database, so the outbox would still be needed | Very high volume would strain the database | More than a few hundred messages a second |
| 3 | One program with two commands | Microservices | One person runs it, and the two halves change together | They are released together | Different teams own the halves |
| 4 | Put the rules that must never break in the database too | Rules in Python only | A bad script or a manual fix cannot close a request without a reason | Some rules exist twice. Tests cover both | Never |
| 5 | Send the whole current state to Salesforce each time | Sending only the change | Sending twice gives the same result | Slightly larger messages | Salesforce users start editing the same fields |
| 6 | Work out each decision in [plain functions](../../src/civicloop/rules.py) with no database | Rules inside database code | Each row of a [decision table](../business/decision-tables.md) is one fast test | One more layer | Never |
| 7 | Build simulators that copy real behaviour, including awkward parts | Mocked functions in tests | They speak real HTTP, can fail on demand and make the demonstration work with no accounts | They can differ from the real products | Keep them, but test against real accounts |
| 8 | Client credentials for systems, a password and a cookie for people | Microsoft Entra ID | Works on any laptop with no tenant | Passwords to look after | Before real staff use it. Entra ID is the next step |
| 9 | One server with Docker Compose | Kubernetes or Azure Container Apps | One server fits the load, and shows networking, firewall, backup and restore work | No automatic scaling or switch-over | Uptime matters more than cost |
| 10 | Plain HTML, CSS and JavaScript | React | Four pages, no build step, and a strict security policy | Less help with large screens | The console grows past a few pages |

## Left out on purpose

Kubernetes, microservices, a separate queue, a data warehouse, forecasting, a chatbot, a mobile app and resident accounts. None of them helps a resident understand why a request closed, and each would take time from the parts that do.
