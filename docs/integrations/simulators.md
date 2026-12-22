[Docs](../README.md) / [Integrations](README.md) / **Simulators**

# Simulators

[`src/simulators`](../../src/simulators) is a small FastAPI app that pretends to be Salesforce and ServiceNow. It uses real HTTP, issues and checks real tokens, and can fail whenever you tell it to. From CivicLoop's side it looks the same as the real thing.

## What they copy

| Behaviour | Salesforce | ServiceNow |
|---|---|---|
| Client-credentials sign-in with tokens that end | Yes. Like Salesforce, it does not say when | Yes |
| Error formats | `[{errorCode, message}]` | `{error: {message, detail}, status}` |
| Unknown field when saving | Refused with `INVALID_FIELD` | Silently ignored |
| Unknown field in a search | Does not apply | Ignored, and returns any row |
| Change counter | Does not apply | `sys_mod_count` |
| Rules | A closed case needs an outcome, and statuses are a fixed list | A group name needs `sysparm_input_display_value` |
| Paging | `nextRecordsUrl` | `sysparm_offset` |
| Sending events | Signed, and repeated until answered | Same |

## What they don't copy

Field and row permissions, governor limits, flows, approvals, the actual screens, realistic latency, and anything CivicLoop doesn't call. So if something works against the simulator, the logic is right, but that doesn't prove the real products are set up correctly.

## Breaking things on purpose

The control endpoints are only reachable from inside the Compose network, or when you run without Docker. Nginx never forwards them.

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

Use `calls` or `seconds` to control when a fault ends, and `match` to only hit requests containing some text. [`scripts/drill.py`](../../scripts/drill.py) combines these into full failure drills.

---

Previous: [ServiceNow](servicenow.md) &nbsp;|&nbsp; Next: [Operations](../operations/README.md)
