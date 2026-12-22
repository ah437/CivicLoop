[Docs](../README.md) / [Architecture](README.md) / **Technical decisions**

# Technical decisions

Every one of these choices has a downside. Here are the main ones, what each one costs, and when I'd change it.

| # | Choice | Instead of | Why | Downside | Revisit when |
|---|---|---|---|---|---|
| 1 | Inbox and outbox, in the same transaction as the change | Calling the other system inside the request | A crash between "saved" and "sent" would lose the update. The [failure test](testing.md#the-failure-test) shows how often that actually happens | The worker polls the DB about 4 times a second per sender | Probably never, for this problem |
| 2 | PostgreSQL as the queue | Azure Service Bus, RabbitMQ | A separate queue can't join the DB transaction, so you'd still need the outbox | Very high volume would put load on the DB | A few hundred messages a second |
| 3 | One codebase, two processes | Microservices | It's run by one person, and both halves change together anyway | They have to ship together | Separate teams own them |
| 4 | Critical rules in the DB as well as in Python | Python only | A bad script or a manual fix still can't close a request without a reason | Some rules live in two places, but tests cover both | Never |
| 5 | Send Salesforce the full state every time | Send only what changed | Sending it twice gives the same result, so retries are safe | Slightly bigger payloads | Agents start editing the same fields |
| 6 | Business rules as [pure functions](../../src/civicloop/rules.py) | Rules mixed into DB code | Each row of a [decision table](../business/decision-tables.md) turns into one fast unit test | One more layer of code | Never |
| 7 | Simulators that speak real HTTP | Mocked functions | They can drop replies, go down and rename fields on demand, and the demo works without any accounts | They can drift away from how the real products behave | Keep them, but test against real accounts too |
| 8 | Client credentials for systems, password and cookie for people | Microsoft Entra ID | Works on any laptop without setting up a tenant | Passwords to manage | Before any real staff use it |
| 9 | One VM with Docker Compose | Kubernetes, Container Apps | Handles the load fine, and you can see exactly how the networking, firewall, backup and restore work | No autoscaling or failover | Uptime matters more than cost |
| 10 | Plain HTML, CSS and JS | React | Only four pages, no build step, strict CSP | Less structure if the UI gets big | The console grows past a few pages |

## What got left out

Kubernetes, microservices, a message broker, a data warehouse, forecasting, a chatbot, a mobile app and resident accounts. I skipped all of these because none of them help a resident understand why their request was closed, and they'd have taken time away from the parts that do.

---

Previous: [API](api.md) &nbsp;|&nbsp; Next: [Testing](testing.md)
