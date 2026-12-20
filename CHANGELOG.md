# Changelog

## 1.1.0, 20 December 2026

- Deployed to Azure with one command, and checked from outside. A drill, a backup restore and the access review ran there
- Fixed: parallel image builds failed on the server, and the drill was signed out over plain HTTP

- Power BI: the report now opens in Power BI Desktop, its numbers are checked, and the docs have real screenshots
- Online wording test that scores itself and stores no personal details
- Wording review: four messages fixed (version C)
- The public demo stays on the simulators when a real Salesforce org or ServiceNow instance is connected
- Salesforce row locks and daily limits are retried instead of stopping for a person
- The signing key can be changed without signing anyone out
- Azure: swap space for the 1 GB server, and certificate renewal that works while Nginx is running
- Salesforce: status values and permission sets are deployed, not clicked together by hand
- Fixed: the website treated an empty reply as an error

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
