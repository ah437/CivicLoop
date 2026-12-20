[Docs](../README.md) / [Operations](README.md) / **Power BI report**

# Power BI report

A four-page report on top of the same DB, for whoever runs the service or decides what to change next.

> [!IMPORTANT]
> The report was built as text files (PBIP) and checked against Microsoft's schemas, but it hasn't been opened in Power BI Desktop yet, since that only runs on Windows.

| Page | Question it answers | Who it's for |
|---|---|---|
| **Operations** | Are messages getting through, and what needs a person? | The operator, weekly |
| **Product** | Do people understand what happened to their request? | Product decisions, after each test round |
| **Process** | What changes when the rules change? | Business analysis |
| **One request** | What happened, step by step? | Drill-through from a parked message |

<img src="../images/power-bi-preview-operations.png" alt="Preview of the Operations page" width="100%">
<img src="../images/power-bi-preview-process.png" alt="Preview of the Process page" width="100%">

*Not Power BI screenshots. A script drew these from the report's own layout and sample data, to check that everything fits.*

## Opening it

You'll need Windows and [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop) (free). No DB and no account.

1. Download the repo and open `powerbi/CivicLoop.pbip`.
2. When it asks how to connect to the sample files, pick **Anonymous**. If it asks about privacy levels, pick **Public**. The files are simulated and already public.
3. Hit **Refresh**.
4. Check the numbers below. They were worked out from the same files outside Power BI, so if something doesn't match, the report has a bug.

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
6. Take real screenshots and replace the previews above.

If a visual errors out, fix it in Power BI Desktop and save. It writes back to the same text files, so the fix shows up as a normal Git diff.

## Using live data

Under **Transform data**, **Edit parameters**, set `Source` to `Database` and fill in the server and DB name. Sign in as `civicloop_report` with `REPORT_DB_PASSWORD`. That login can only read the `report` views. The Compose DB isn't exposed publicly, so use an SSH tunnel or run without Docker.

Refresh it by hand. Scheduled refresh against a private DB needs a gateway machine, which isn't worth it for a weekly look.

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

Filters follow the arrows. `Request` deliberately isn't linked to `Calendar`. There'd be two paths from a date to a message, and Power BI would switch one off.

| Choice | Why |
|---|---|
| Views, not tables | The service can change its tables without breaking the report |
| Counts for test answers, not percentages | With six people, 83% sounds a lot more solid than it is |
| A message that's still waiting counts as late | Otherwise an outage makes the on-time number look *better* |
| Delivery time, not request duration | Request durations come from the simulators, so showing them as performance would be misleading |
| `SAMPLE` answers flagged in red | They're made up, to show how the page works |

The sample data comes from one real six-minute run with faults switched on. The export spreads it over 14 days so the charts have a shape. Everything else is as measured. To regenerate it, run `scripts/export_powerbi_sample.py`.

Measures are defined in [`Measures.tmdl`](../../powerbi/CivicLoop.SemanticModel/definition/tables/Measures.tmdl), each with a description that also shows up inside Power BI.

## Reading it

| If you see | Then |
|---|---|
| On-time share below 95% | Open *Why attempts failed*. *Unavailable* is on their side. *Refused* is a field or a rule, and needs a person |
| *Failed, then arrived* climbing while on-time looks fine | Retries are hiding a problem. Talk to that system's owner before it gets worse |
| The same error on several parked messages | One cause. Fix it once, replay them all |
| *Confident but wrong* above 1 in 30 | Stop and rewrite the wording, even if *Understood* went up |

## What's been checked

| Check | Result |
|---|---|
| Report files against Microsoft's published schemas | 41 files, 0 problems |
| Data model loaded with Microsoft's Tabular library | 14 tables, 11 relationships, 19 measures, no errors |
| Every field exists, samples have every column, visuals fit and don't overlap | [`check_powerbi.py`](../../scripts/check_powerbi.py), in CI |
| DAX returns the right numbers | **Not checked.** That needs Power BI, hence the table above |

---

Previous: [Security](security.md) &nbsp;|&nbsp; Next: [Product](../product/README.md)
