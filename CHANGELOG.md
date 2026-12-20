# Changelog

## 1.0.1, 20 December 2026

Design and documentation. No change to the API, the DB or the business rules.

- New identity: logo, colours, and a toolkit that draws every diagram
- Redesigned UI, with a live route that shows each message travelling between systems
- Picking a situation now shows a saved example right away
- Map of cancelled requests by ward on the real-data page
- README rewritten, docs reorganised into five sections

## 1.0.0, 20 December 2026

First complete version.

- One request followed from report to outcome, in five scenarios and three views
- Service with an inbox and outbox, ordered delivery, retries, replay and comparison of records
- Simulated Salesforce and ServiceNow that can fail on demand
- Operations page with sign-in, roles and an audit log
- Real Toronto and Vancouver figures on how requests end
- Power BI project with four pages
- Containers, Azure definition, backup, restore, drills and access review
- 24 requirements, each with a test

Five defects were found and fixed along the way. [Incidents](docs/operations/incidents.md) lists them.

**Not yet proved:** real Salesforce, real ServiceNow, Azure, Power BI Desktop, and usability with real people. See [status](docs/status.md).
