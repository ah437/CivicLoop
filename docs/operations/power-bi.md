[Docs](../README.md) / [Operations](README.md) / **Power BI report**

# Power BI report

A four-page report built on the same DB, for whoever runs the service or decides what to change next.

| Page | Question it answers | Who it's for |
|---|---|---|
| **Operations** | Are messages getting through, and what needs a person? | The operator, weekly |
| **Product** | Do people understand what happened to their request? | Product decisions, after each test round |
| **Process** | What changes when the rules change? | Business analysis |
| **One request** | What happened, step by step? | Drill-through from a parked message |

<img src="../images/power-bi-operations.png" alt="Operations page in Power BI Desktop: 99.0% sent on time, 6 stopped, 87 recovered" width="100%">
<img src="../images/power-bi-process.png" alt="Process page: 1,634 of 2,000 cases kept one reference under the current rules, and all 2,000 under the proposed ones" width="100%">

<details>
<summary>The other two pages</summary>

<img src="../images/power-bi-product.png" alt="Product page, with invented SAMPLE answers" width="100%">
<img src="../images/power-bi-request.png" alt="One request, opened by drilling through from a stopped message" width="100%">
</details>

*Screenshots from Power BI Desktop, 20 December 2026, using the sample files.*

## Opening it

You'll need Windows and [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (free). No DB and no account.

1. Download the repo and open `powerbi/CivicLoop.pbip`.
2. When it asks how to connect to the sample files, pick **Anonymous**. If it asks about privacy levels, pick **Public**. The files are simulated and already public.
3. Click **Refresh now** in the yellow bar. The report opens empty until you do.
4. Check the numbers below. I calculated them from the same files outside Power BI, so if something doesn't match, there's a bug in the report. All of them matched on 20 December 2026.

| Measure, with no filters | Expected |
|---|---|
| Sent within 60 seconds | 99.0% (1,990 of 2,010) |
| Stopped, need a person | 6 |
| Failed, then arrived without help | 87 |
| 95% were sent within | 1.1 seconds |
| Why attempts failed | Unavailable 123, Busy 16, Timeout 10, Refused 6 |
| Understood (Product page) | 32 of 60, all `SAMPLE` |
| Kept one reference (Process page) | Current 1,634, Proposed 2,000 |
| Told the reason (Process page) | Current 1,421, Proposed 2,000 |

5. Right-click a parked message on the first page, then **Drill through**, **One request**. The steps should belong to that request only.

If a visual throws an error, fix it in Power BI Desktop and save. It writes back to the same text files, so the fix shows up as a normal Git diff.

## Using live data

Under **Transform data**, **Edit parameters**, set `Source` to `Database` and fill in the server and DB name. Sign in as `civicloop_report` with `REPORT_DB_PASSWORD`. That login can only read the `report` views. The Compose DB isn't exposed publicly, so use an SSH tunnel or run without Docker.

Refresh it manually. Scheduled refresh against a private DB needs a gateway machine, which isn't worth it for something you check once a week.

## Data model

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "primaryColor": "#ffffff", "primaryBorderColor": "#1d2758", "primaryTextColor": "#1d2758", "lineColor": "#56608a", "secondaryColor": "#fff1b3", "tertiaryColor": "#f4f6fb", "clusterBkg": "#f4f6fb", "clusterBorder": "#c9d0e6", "edgeLabelBackground": "#ffffff", "actorBkg": "#ffffff", "actorBorder": "#1d2758", "signalColor": "#1d2758", "noteBkgColor": "#fff1b3", "noteBorderColor": "#e2c65a", "activationBkgColor": "#e6eaf6"}}}%%
flowchart LR
    Calendar --> Message & Attempt & Health & Incident & Count[Page count]
    System --> Message & Attempt
    Scenario --> Message & Answer[Test answer]
    Request --> Message & Step
    Process[Process case]
    Decision
```

Filters follow the arrows. `Request` isn't linked to `Calendar` on purpose, because then there'd be two paths from a date to a message and Power BI would turn one of them off.

| Choice | Why |
|---|---|
| Views, not tables | The service can change its tables without breaking the report |
| Counts for test answers, not percentages | With six people, 83% sounds a lot more solid than it is |
| A message that's still waiting counts as late | Otherwise an outage would make the on-time KPI look *better* |
| Delivery time, not request duration | Request durations come from the simulators, so showing them as performance would be misleading |
| `SAMPLE` answers flagged in red | They're made up, to show how the page works |

The sample data comes from one real six-minute run with faults turned on. The export spreads it over 14 days so the charts have something to show. Everything else is exactly as measured. To regenerate it, run `scripts/export_powerbi_sample.py`.

Measures are defined in [`Figures.tmdl`](../../powerbi/CivicLoop.SemanticModel/definition/tables/Figures.tmdl), each with a description that also shows up inside Power BI.

## Reading it

| If you see | Then |
|---|---|
| On-time share below 95% | Open *Why attempts failed*. *Unavailable* means the problem is on their side. *Refused* means a field or a rule, and needs a person |
| *Failed, then arrived* going up while on-time looks fine | Retries are covering up a problem. Talk to whoever owns that system before it gets worse |
| The same error on several parked messages | It's probably one cause. Fix it once and replay them all |
| *Confident but wrong* above 1 in 30 | Stop and rewrite the wording, even if *Understood* went up |

## What's been checked

| Check | Result |
|---|---|
| Report files against Microsoft's published schemas | 41 files, 0 problems |
| Data model loaded with Microsoft's Tabular library | 14 tables, 11 relationships, 19 measures, no errors |
| Every field exists, samples have every column, visuals fit and don't overlap | [`check_powerbi.py`](../../scripts/check_powerbi.py), in CI |
| Opens and refreshes in Power BI Desktop | Yes, after one fix. See below |
| DAX returns the right numbers | All 8 rows in the table above match. So do the four KPI cards when filtered to ServiceNow: 99.8%, 0, 63 and 7.7 seconds |
| Drill-through | One request, 7 steps and 5 messages, same as the files |
| `Database` mode | **Not checked yet** against a live DB |

### What opening it for real turned up

| Problem | Why the other checks missed it |
|---|---|
| The report wouldn't open. Power BI Desktop refuses a table called `Measures` | Microsoft's schemas and its Tabular library both accept the name. The table is now `Figures`, and CI rejects the old name |
| The drill-through page showed 1 message when there were 5 | Power BI passes the clicked row's filters along unless told not to |
| Pale titles, cut-off text, an empty row and a total that didn't make sense | You only catch these by actually looking at it |

---

Previous: [Security](security.md) &nbsp;|&nbsp; Next: [Product](../product/README.md)
