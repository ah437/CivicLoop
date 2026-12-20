# Security

The data is simulated, but the design treats it as if it were not.

## Threats and answers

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

## Azure

- One open door for the public (ports 80 and 443). SSH only from one address, and only with a key.
- The database has no public address.
- The server reads its database password from Key Vault with its own identity.
- [`access-review.ps1`](../../scripts/access-review.ps1) lists who has access and flags what should not be there. Run it monthly.

## Known gaps

- **No single sign-on or second factor.** Use Microsoft Entra ID before real staff sign in.
- **One signing key.** Changing it signs everyone out. Two overlapping keys would avoid that.
- **No outside security review or penetration test.**
- **Secrets on the server are in a file** that only the owner can read. Reading them from Key Vault at start would be better.

Found a problem? See [SECURITY.md](../../SECURITY.md).
