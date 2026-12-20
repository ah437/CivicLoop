# Power BI report

One report, for the people who run and improve the service. It answers four questions:

| Page | Question | For |
|---|---|---|
| **Operations** | Are messages arriving, and what needs a person? | Operator, every week |
| **Product** | Can people say what happened to their request? | Product decisions, after each test round |
| **Process** | What changes when the rules change? | Business analysis |
| **One request** | What happened, step by step? | Opened by drilling through from a stopped message |

**Status: built as files and checked, but never opened in Power BI Desktop**, which runs only on Windows. [What was checked](#what-was-checked) has the detail.

![Preview of the Operations page, drawn by a script from the report's layout and data](images/power-bi-preview-operations.png)

![Preview of the Process page](images/power-bi-preview-process.png)

*Drawn by a script from the report's own layout and sample files, to check the arrangement. Power BI will look different.*

## First opening

Needs Windows and [Power BI Desktop](https://www.microsoft.com/power-platform/products/power-bi/desktop), which is free. No database, and no account.

1. Download the repository, and open `powerbi/CivicLoop.pbip`.
2. When asked how to connect to the sample files, choose **Anonymous**. If it asks about privacy levels, choose **Public**. The files are simulated and already public.
3. Select **Refresh**.
4. Compare the first page with this table. It was calculated from the same files outside Power BI, so a difference means a mistake in the report.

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

5. On the first page, right-click a stopped message, then **Drill through**, **One request**. Check that the steps are for that request only.
6. Take screenshots, replace the preview above, and change the status on this page.

If a visual shows an error, fix it in Power BI Desktop and save. It writes back to the same text files, so Git shows exactly what changed.

## Use live data

**Transform data**, **Edit parameters**: set `Source` to `Database`, and give the server and database name. Sign in as `civicloop_report` with `REPORT_DB_PASSWORD`. That login can read the `report` views and nothing else. The Compose database has no public port, so use an SSH tunnel or run without Docker.

Refresh by hand. Automatic refresh of a private database needs a gateway computer, which is not worth running for a weekly review.

## The data

```mermaid
flowchart LR
    Calendar --> Message & Attempt & Health & Incident & Count[Page count]
    System --> Message & Attempt
    Scenario --> Message & Answer[Test answer]
    Request --> Message & Step
    Process[Process case]
    Decision
```

Filters flow along the arrows. *Request* is not linked to *Calendar* on purpose: two paths from a date to a message would be ambiguous, and Power BI would switch one off.

| Choice | Why |
|---|---|
| Views, not tables | The service can change its tables without breaking the report |
| Counts for test answers, never percentages | With 6 people, 83% sounds like more than it is |
| A message still waiting counts as late | Otherwise an outage would make the figure look better |
| Time from queued to sent, not request duration | Request durations here are invented by the simulators. Showing them as performance would mislead |
| `SAMPLE` answers flagged in red | They are invented |

The sample comes from one real run of the software with failures added. That run took 6 minutes, so the export spreads its requests over 14 days to give the chart a shape. Everything else is as measured. Remake it with `scripts/export_powerbi_sample.py`.

Definitions of the measures are in [`Measures.tmdl`](../powerbi/CivicLoop.SemanticModel/definition/tables/Measures.tmdl), each with a description that also shows inside Power BI.

## Using it to decide

| You see | Then |
|---|---|
| On-time share under 95% | Open *Why attempts failed*. *Unavailable* is the other system. *Refused* is a field or a rule, and needs a person |
| *Failed, then arrived* growing while the on-time share holds | The retries are hiding a problem. Talk to the owner of that system before it gets worse |
| The same error on several stopped messages | One cause. Fix it once, then send them all again |
| *Confident but wrong* above 1 in 30 | Stop and rewrite the wording, even if *Understood* went up |

## What was checked

| Check | Result |
|---|---|
| Every report file against Microsoft's published schemas | 41 files, 0 problems |
| Data model loaded with Microsoft's Tabular library | 14 tables, 11 relationships, 19 measures, no errors |
| Every field used exists, sample files have every column, visuals fit and do not overlap | `scripts/check_powerbi.py`, on every change |
| Formulas give the right numbers | **Not checked.** It needs Power BI. Use the table above |
