# Salesforce integration

**Status: written and checked against the simulator. Not yet tried in a real Salesforce org.**

| | |
|---|---|
| Salesforce owns | The case, the resident, the conversation |
| CivicLoop owns | The reference number, the status, the outcome |
| Into CivicLoop | An Apex trigger sends `case.created` and `case.withdrawn` after the case is saved |
| Out of CivicLoop | The worker updates the case through the REST API |
| Sign-in | OAuth 2.0 client credentials in both directions |

## Fields

CivicLoop writes every field on every update, so sending an update twice does no harm.

| Case field | Comes from | Direction | Notes |
|---|---|---|---|
| `Id` | Salesforce | In | Saved as `crm_case_id`. Never changes |
| `CivicLoop_Request_Type__c` | Agent | In | Must be a known type, or the event is refused |
| `CivicLoop_Location_Key__c` | Agent | In | Used to spot duplicate reports |
| `CivicLoop_Withdrawn__c` | Agent | In | Ticking it sends `case.withdrawn` |
| `Status` | CivicLoop | Out | New, Assigned, Working, Linked, Closed. Add these values to the picklist |
| `CivicLoop_Reference__c` | CivicLoop | Out | The number to give the resident. Unique |
| `CivicLoop_Division__c` | CivicLoop | Out | Team name |
| `CivicLoop_Outcome__c` | CivicLoop | Out | A validation rule refuses a closed case without it |
| `CivicLoop_Outcome_Note__c` | CivicLoop | Out | Note from the team |
| `CivicLoop_Linked_To__c` | CivicLoop | Out | The earlier report, if joined |
| `CivicLoop_Needs_Review__c` | CivicLoop | Out | A supervisor must choose the team |

## Calls

| Purpose | Call |
|---|---|
| Sign in | `POST /services/oauth2/token` with `grant_type=client_credentials` |
| Update a case | `PATCH /services/data/v62.0/sobjects/Case/{id}` → 204 |
| Compare records | `GET /services/data/v62.0/query?q=SELECT … WHERE CivicLoop_Reference__c != null`, following `nextRecordsUrl` |

## Errors and what we do

| Answer | Meaning | Action |
|---|---|---|
| 401 `INVALID_SESSION_ID` | Token ended | Get a new token once, then stop |
| 400 `INVALID_FIELD` | A field was renamed or removed | Stop. A person must fix the field |
| 400 `FIELD_CUSTOM_VALIDATION_EXCEPTION` | A validation rule refused the update | Stop |
| 404 | The case was deleted | Stop |
| 429, 5xx, no answer | Busy or down | Try again |

## Connect a real org

You need a free Developer Edition org and the Salesforce CLI.

1. Add the five `Status` values to the Case picklist: Setup, Object Manager, Case, Fields, Status.
2. Create an **External Client App** with the client-credentials flow and the `api` scope. Run it as an integration user who can read and edit cases and nothing else. Use this rather than a username-password flow.
3. Create a named credential called `CivicLoop` that points to your CivicLoop address and signs in with a client from `civicloop create-client salesforce --scope events:crm`.
4. Deploy: `cd integrations/salesforce && sf project deploy start --test-level RunLocalTests`.
5. Give the integration user and your agents access to the new fields with a permission set.
6. In `.env`, set `CRM_BASE_URL` to `https://<your-domain>.my.salesforce.com`, and `CRM_CLIENT_ID` and `CRM_CLIENT_SECRET` from step 2. Restart the worker.
7. Create a case with a request type and a location. Check that a reference number appears on it.

**Check these first, because the simulator cannot prove them:** the Apex code compiles, the trigger sends on insert, the integration user can write every field, and the picklist accepts the five statuses.
