[Docs](../README.md) / [Operations](README.md) / **Security**

# Security

The data is fake, but the design assumes it isn't.

## Threats, and what stops them

| Threat | Answer | Proof |
|---|---|---|
| Someone sends fake updates | Every event needs a token. Tokens last 30 minutes and name their scope | `test_no_token_wrong_key_expired_and_wrong_audience_are_refused` |
| One system is taken over | Salesforce's token cannot send work-order events, and the reverse | `test_each_application_can_only_do_its_own_job` |
| The database of secrets leaks | Secrets and passwords are saved as salted scrypt hashes | `test_passwords_are_hashed_and_compared_safely` |
| Guessing a password | Account locks for 15 minutes after 5 tries. 10 tries a minute for each address. A wrong name takes as long as a wrong password | `test_account_locks_after_five_wrong_passwords` |
| Another site makes a signed-in person click | Cookie is `SameSite=Strict` and `HttpOnly`, and every change needs a header other sites cannot send | `test_change_without_the_page_header_is_refused` |
| Script injection | Pages write text as text, never as HTML, and the browser is told to run only our own scripts | `Content-Security-Policy` in [`app.py`](../../src/civicloop/api/app.py) |
| SQL injection | Values are always sent separately from the query | `ruff` rule S608 in CI |
| The service is taken over | Its database login cannot delete requests, change rules, change roles or drop tables. Containers run without root, with a read-only disk | `test_database_roles_have_least_access` |
| Someone changes history | History and the audit log refuse changes, even from the service | `test_closed_requests_and_history_cannot_be_rewritten` |
| Someone leaves the team | Accounts are checked on every click, so access ends at once | `test_switching_someone_off_ends_their_session_at_once` |
| Flooding | Nginx and the API limit each address. Bodies over 64 KB are refused | `test_large_bodies_and_headers` |
| A secret is committed | `.env` is ignored, and a program will not start with a missing or short secret | `test_the_program_will_not_start_with_a_weak_secret` |

## Who can do what

| | Read requests | Send events | Replay, skip, assign | Change access |
|---|---|---|---|---|
| Visitor | Demonstration runs only | No | No | No |
| Application | With `requests:read` | Own kind only | No | No |
| Viewer | Yes | No | No | No |
| Operator | Yes | No | Yes, and it is logged | No |
| Administrator of the server | Yes | No | Yes | Yes, from the command line |

## In Azure

- Only ports 80 and 443 are public. SSH works from one address, with a key.
- The DB has no public address at all.
- The server reads the DB password from Key Vault using its own managed identity.
- [`access-review.ps1`](../../scripts/access-review.ps1) lists who has access and flags anything odd. Run it monthly.

## Changing the signing key

Move the current `SIGNING_KEY` to `PREVIOUS_SIGNING_KEY`, put a new value in `SIGNING_KEY`, and restart the API. Tokens signed with either key work, so nobody gets signed out. Clear the old one a day later.

## Known gaps

- **No SSO or MFA.** Entra ID should go in before any real staff log in.
- **No external review or pen test.**
- **Secrets sit in a file on the server**, readable only by its owner. Loading them from Key Vault at startup would be better.

Found something? See [SECURITY.md](../../SECURITY.md).

---

Previous: [Incidents and drills](incidents.md) &nbsp;|&nbsp; Next: [Power BI report](power-bi.md)
