# How this was built

Abid chose the problem, the audience and the priorities, and directed the work. Claude, an AI assistant made by Anthropic, wrote most of the code, tests and documents from that direction. The commit history shows this.

That is worth saying plainly, because a portfolio should not claim more than it shows. What it can show is the thinking: why this problem, why this design, what was left out, and what the tests did and did not prove.

## Before presenting it

Anyone presenting this project should be able to do these without help:

1. Draw the architecture from memory, and explain why the inbox and outbox exist.
2. Explain why a lost reply is harder than an outage, and show the line that handles it.
3. Run `scripts/drill.py renamed`, find the stopped message, explain the cause and repair it.
4. Change a business rule, such as the 14-day window, in the database, the document and the tests.
5. Add a new outcome from start to finish.
6. Write the SQL for "which messages took longer than 60 seconds yesterday, and why?"
7. Explain one decision they disagree with, and what they would do instead.

## The best next steps are personal

The parts that only a person can do are also the ones worth most in an interview: connecting the real products, deploying to Azure, opening the Power BI report, and watching six people try to understand the answers. [Status](status.md) lists them.
