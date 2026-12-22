[Docs](../README.md) / [Product](README.md) / **Wording review**

# Wording review

I went through every message a resident can get, one by one, against five questions. This was a review done within the project, with AI help. It's **not user testing**, since nobody outside the project took part. The point was to catch the obvious mistakes so the [first real test](wording-test.md) isn't wasted on them.

1. Is it true at the moment it's shown?
2. Does it say what happened, in words a resident uses?
3. Does it say what to do next?
4. Does it match what's on the screen?
5. Could following it cause trouble?

## What was wrong

| Message | Problem | Now |
|---|---|---|
| **With the right team** | We don't know that yet. The team hasn't accepted it, and one demo moves it right after | **A team has your request** |
| **Moved to the right team** | Same issue. A request can move twice | **Moved to a different team** |
| *Read the note from the team below* | The note is shown above this line, and reading it isn't a next step | *Read the note from the team. If you still need help, contact us and give your reference number.* |
| *Contact 311 and give your reference number* | Someone might call the real 311 with a number from this demo | *Contact us and give your reference number* |

Together these are wording version C.

## What held up

- All seven outcomes say what happened and what to do next.
- No message uses *cancelled*, *work order*, *division*, *duplicate* or *reassigned*. A [test](../../tests/test_wording.py) checks this.
- It reads at about a grade 4 level (Flesch-Kincaid), and no sentence is longer than 18 words.

## Workflow problems found on the way

| Where | Problem | Fixed |
|---|---|---|
| Website | An empty reply was treated as an error. Page counts hid it, and walking through the new test is what exposed it | Yes, with a browser test |
| Connecting real products | The public demo would have sent made-up cases to the real Salesforce org, where every update fails | Demo traffic always stays on the simulators |
| Salesforce errors | Two errors that clear up on their own were treated as permanent, so someone would have been called in for nothing | Now retried, with a test for each |

## Still a guess

- Whether people read past the headline.
- Whether *Already reported. We joined the two reports* sounds like a brush-off.
- Whether *The work was not done* sounds like blame.

Only testing with real people can answer those.

---

Previous: [Wording test](wording-test.md) &nbsp;|&nbsp; Next: [Business analysis](../business/README.md)
