[Docs](../README.md) / [Operations](README.md) / **Security**

# Security

The data is all fake, but I designed it as if it were real.

## Threats, and what stops them

| Threat | How it's handled | Test or check |
|---|---|---|
| Someone sends fake updates | Every event needs a token. Tokens last 30 minutes and name their scope | `test_no_token_wrong_key_expired_and_wrong_audience_are_refused` |
| One system is compromised | Salesforce's token can't send work-order events, and vice versa | `test_each_application_can_only_do_its_own_job` |
| The DB of secrets leaks | Secrets and passwords are saved as salted scrypt hashes | `test_passwords_are_hashed_and_compared_safely` |
| Password guessing | The account locks for 15 minutes after 5 tries, with a limit of 10 tries a minute per IP. A wrong username takes as long as a wrong password | `test_account_locks_after_five_wrong_passwords` |
| CSRF (another site tricks a logged-in user into clicking) | The cookie is `SameSite=Strict` and `HttpOnly`, and every change needs a header other sites can't send | `test_change_without_the_page_header_is_refused` |
| XSS | Pages insert text as text, never as HTML, and the browser is told to only run our own scripts | `Content-Security-Policy` in [`app.py`](../../src/civicloop/api/app.py) |
| SQL injection | Values are always passed as parameters, never built into the query | `ruff` rule S608 in CI |
| The service is compromised | Its DB login can't delete requests, change rules, change roles or drop tables. Containers run as non-root, with a read-only filesystem | `test_database_roles_have_least_access` |
| Someone edits history | History and the audit log reject changes, even from the service | `test_closed_requests_and_history_cannot_be_rewritten` |
| Someone leaves the team | Accounts are checked on every click, so access ends immediately | `test_switching_someone_off_ends_their_session_at_once` |
| Flooding | Nginx and the API rate-limit each IP. Bodies over 64 KB are rejected | `test_large_bodies_and_headers` |
| A secret gets committed | `.env` is gitignored, and the app won't start with a missing or short secret | `test_the_program_will_not_start_with_a_weak_secret` |

## Who can do what

| | Read requests | Send events | Replay, skip, assign | Change access |
|---|---|---|---|---|
| Visitor | Demonstration runs only | No | No | No |
| Application | With `requests:read` | Own kind only | No | No |
| Viewer | Yes | No | No | No |
| Operator | Yes | No | Yes, and it's logged | No |
| Server admin | Yes | No | Yes | Yes, from the CLI |

## In Azure

- Only ports 80 and 443 are public. SSH works from one address, with a key.
- The DB has no public address at all.
- The server gets the DB password from Key Vault using its own managed identity.
- [`access-review.ps1`](../../scripts/access-review.ps1) lists who has access and flags anything weird. Run it once a month.

## Changing the signing key

Move the current `SIGNING_KEY` to `PREVIOUS_SIGNING_KEY`, put a new value in `SIGNING_KEY`, and restart the API. Tokens signed with either key still work, so nobody gets logged out. Remove the old one a day later.

## Known gaps

- **No SSO or MFA.** Entra ID should be added before any real staff log in.
- **No external review or pen test.**
- **Secrets are stored in a file on the server**, readable only by its owner. Loading them from Key Vault at startup would be better.

If you find something, see [SECURITY.md](../../SECURITY.md).

---

Previous: [Incidents and drills](incidents.md) &nbsp;|&nbsp; Next: [Power BI report](power-bi.md)
