[Docs](../README.md) / [Architecture](README.md) / **Technical decisions**

# Technical decisions

Every choice here has a downside. These are the main ones, with what each costs and when it'd be worth changing.

| # | Choice | Instead of | Why | Downside | Revisit when |
|---|---|---|---|---|---|
| 1 | Inbox and outbox, in the same transaction as the change | Calling the other system inside the request | A crash between "saved" and "sent" would lose the update. The [failure test](testing.md#the-failure-test) shows how often that bites | The worker polls the DB about 4 times a second per sender | Never, for this problem |
| 2 | PostgreSQL as the queue | Azure Service Bus, RabbitMQ | A separate queue can't join the DB transaction, so you'd still need the outbox | Very high volume would put load on the DB | A few hundred messages a second |
| 3 | One codebase, two processes | Microservices | One person runs it, and both halves change together | They ship together | Separate teams own them |
| 4 | Critical rules in the DB as well as in Python | Python only | A bad script or a manual fix still can't close a request without a reason | Some rules live in two places. Tests cover both | Never |
| 5 | Send Salesforce the full state every time | Send only what changed | Sending it twice gives the same result | Slightly bigger payloads | Agents start editing the same fields |
| 6 | Business rules as [pure functions](../../src/civicloop/rules.py) | Rules mixed into DB code | Each row of a [decision table](../business/decision-tables.md) becomes one fast unit test | An extra layer | Never |
| 7 | Simulators that speak real HTTP | Mocked functions | They can drop replies, go down and rename fields, and the demo runs without accounts | They can drift from the real products | Keep them, and test against real accounts too |
| 8 | Client credentials for systems, password and cookie for people | Microsoft Entra ID | Runs on any laptop with no tenant to set up | Passwords to look after | Before any real staff use it |
| 9 | One VM with Docker Compose | Kubernetes, Container Apps | Fits the load, and the networking, firewall, backup and restore are all visible | No autoscaling or failover | Uptime starts to matter more than cost |
| 10 | Plain HTML, CSS and JS | React | Four pages, no build step, strict CSP | Less help if the UI gets big | The console grows past a few pages |

## What got left out

Kubernetes, microservices, a message broker, a data warehouse, forecasting, a chatbot, a mobile app and resident accounts. None of them would help someone understand why their request was closed, and all of them would've taken time away from the parts that do.

---

Previous: [API](api.md) &nbsp;|&nbsp; Next: [Testing](testing.md)
