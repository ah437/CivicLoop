[Docs](README.md) / **How this was built**

# How this was built

I picked the problem, the audience and the priorities, and directed the work. Claude, an AI assistant from Anthropic, wrote most of the code, tests and docs based on that. You can see it in the commit history.

I'd rather say that up front than have anyone wonder. What the project still shows is the thinking behind it: why this problem, why this design, what got left out, and what the tests do and don't prove.

## Before presenting it

Anyone presenting CivicLoop (including me) should be able to do all of these without help:

1. Draw the architecture from memory, and explain what the inbox and outbox are for.
2. Explain why a lost reply is harder to handle than an outage, and point at the line that deals with it.
3. Run `scripts/drill.py renamed`, find the parked message, explain the cause and fix it.
4. Change a business rule, like the 14-day window, in the DB, the docs and the tests.
5. Add a new outcome end to end.
6. Write the SQL for "which messages took more than 60 seconds yesterday, and why?"
7. Pick one decision they disagree with, and say what they'd do instead.

## What's left is the human part

Connecting the real Salesforce and ServiceNow, and watching six people try to make sense of the answers. (Azure is done and running.) [Project status](status.md) has the steps.

---

Previous: [Traceability](business/traceability.md) &nbsp;|&nbsp; Next: [Brand](brand.md)
