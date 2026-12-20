# Status

What works, what has been proved, and what still needs an account, a computer or a person.

## Proved

| What | How |
|---|---|
| The service, rules, API, worker and simulators | 130 automated tests, on every change |
| Start from a fresh copy with Docker | Every change, on a clean GitHub machine |
| Backup and restore | Every change |
| The website, live and saved | Tests in a real browser |
| Real Toronto and Vancouver figures | Loader checks fingerprints and totals. A fresh download from the City on 20 December 2026 gave exactly the same Toronto counts |

## Written, but not proved

| What | What has been checked | What it needs |
|---|---|---|
| Real Salesforce | The client works against the simulator. The configuration files are valid XML | A free Developer Edition org, and about a day. [Steps](technical/integration-salesforce.md#connect-a-real-org) |
| Real ServiceNow | The client works against the simulator. The scripts have valid syntax | A free developer instance, and about a day. [Steps](technical/integration-servicenow.md#connect-a-real-instance) |
| Azure | The definition compiles. The scripts pass ShellCheck | An Azure subscription, and a few hours. Costs may apply. [Steps](setup.md#put-the-service-on-azure) |
| The access-review script | Passes PowerShell's script analyzer | A deployed resource group |
| The Power BI report | Files match Microsoft's published schemas. The data model loads in Microsoft's own library. Every field exists | Windows with Power BI Desktop, and an hour. [Steps](power-bi.md#first-opening) |
| The public website | The saved copy works in a browser test | One setting on GitHub. [Steps](setup.md#put-the-demonstration-on-the-web-for-free) |

## Not done

| What | Why it matters |
|---|---|
| Usability sessions with real people | The whole product claim is that people understand the answer. Nobody has tested that. [The script is ready](product/wording-test.md) |
| Interviews with residents or 311 staff | The process maps rely on public documents |
| A walk-through of the acceptance tests with someone playing the business | They pass as automated tests, but nobody else has judged them |
| A drill in Azure | Needs the deployment |

## Real, simulated and proposed

| | |
|---|---|
| **Real** | The software, the test results, and the city figures on the outcomes page |
| **Simulated** | Every request, crew and resident. Salesforce and ServiceNow |
| **Invented for layout, and marked `SAMPLE`** | Usability answers in the Power BI report |
| **Proposed** | The business rules, outcomes and wording. They are not City policy |
