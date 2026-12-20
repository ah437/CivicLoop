# The simulators

[`src/simulators`](../../src/simulators) stands in for Salesforce and ServiceNow so that anyone can run the project. They answer over real HTTP and check real tokens. CivicLoop uses the same client code for them as for the real products. Only the address changes.

## What they copy

| Behaviour | Salesforce | ServiceNow |
|---|---|---|
| Client-credentials sign-in with tokens that end | Yes. Like Salesforce, it does not say when | Yes |
| Error formats | `[{errorCode, message}]` | `{error: {message, detail}, status}` |
| Unknown field when saving | Refused with `INVALID_FIELD` | Ignored without a word |
| Unknown field in a search | Does not apply | Ignored, and returns any row |
| Change counter | Does not apply | `sys_mod_count` |
| Rules | A closed case needs an outcome, and statuses are a fixed list | A group name needs `sysparm_input_display_value` |
| Paging | `nextRecordsUrl` | `sysparm_offset` |
| Sending events | Signed, and repeated until answered | Same |

## What they do not copy

Permissions on fields and rows, governor limits, flows, approval, the screens people use, speed, and everything CivicLoop does not call. Passing against the simulator means the logic is right. It does not mean that the real products are set up correctly.

## Break them on purpose

Only from inside the Compose network, or when running without Docker. The web server never forwards these paths.

```bash
curl -X POST localhost:8100/control/faults -H 'Content-Type: application/json' \
     -d '{"system": "WORK", "kind": "lose_reply", "calls": 1}'
```

| `kind` | Effect |
|---|---|
| `down` | 503 |
| `slow` | Answers after 8 seconds. CivicLoop gives up after 5 |
| `busy` | 429 with `Retry-After` |
| `lose_reply` | Does the work, then returns an error |
| `reject_token` | 401 |
| `rename_field` | Acts as if a field no longer exists |

Add `calls` or `seconds` to end the fault, and `match` to hit only calls that contain a piece of text. [`scripts/drill.py`](../../scripts/drill.py) uses these to run whole drills.
