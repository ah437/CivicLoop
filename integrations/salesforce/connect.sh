#!/usr/bin/env bash
# Connects a Salesforce org to a running CivicLoop. Run where the Salesforce CLI is signed in to the org.
#   ./integrations/salesforce/connect.sh <CivicLoop address, such as civicloop-abc.northcentralus.cloudapp.azure.com>
# Needs in the environment, never on the command line:
#   EVENTS_CLIENT_SECRET   from `civicloop create-client salesforce --scope events:crm` on the server
#   INTEGRATION_SECRET     a new random secret for CivicLoop's own sign-in to Salesforce
set -euo pipefail
cd "$(dirname "$0")"
address="${1:?CivicLoop address}"
: "${EVENTS_CLIENT_SECRET:?}" "${INTEGRATION_SECRET:?}"
org=$(sf org display --json)
token=$(jq -r .result.accessToken <<< "$org") instance=$(jq -r .result.instanceUrl <<< "$org") user=$(jq -r .result.username <<< "$org")
api() { curl -fsS -H "Authorization: Bearer $token" -H 'Content-Type: application/json' "$instance/services/data/v62.0/$1" "${@:2}"; }

echo "== 1. Fields, status values, trigger, validation rule, permission sets; all Apex tests"
sf project deploy start --test-level RunLocalTests --wait 20

echo "== 2. CivicLoop's own sign-in (client credentials, runs as $user)"
mkdir -p /tmp/app/connectedApps
cat > /tmp/app/connectedApps/CivicLoop_Integration.connectedApp-meta.xml << XML
<?xml version="1.0" encoding="UTF-8"?>
<ConnectedApp xmlns="http://soap.sforce.com/2006/04/metadata">
    <contactEmail>$(jq -r .result.username <<< "$org")</contactEmail>
    <label>CivicLoop Integration</label>
    <oauthConfig>
        <callbackUrl>https://$address/oauth/unused</callbackUrl>
        <consumerSecret>$INTEGRATION_SECRET</consumerSecret>
        <isClientCredentialEnabled>true</isClientCredentialEnabled>
        <oauthClientCredentialUser>$user</oauthClientCredentialUser>
        <scopes>Api</scopes>
    </oauthConfig>
    <oauthPolicy><ipRelaxation>ENFORCE</ipRelaxation><refreshTokenPolicy>zero</refreshTokenPolicy></oauthPolicy>
</ConnectedApp>
XML
sf project deploy start --metadata-dir /tmp/app --single-package --wait 10 > /dev/null 2>&1 || (cd /tmp && printf '<?xml version="1.0"?><Package xmlns="http://soap.sforce.com/2006/04/metadata"><types><members>*</members><name>ConnectedApp</name></types><version>62.0</version></Package>' > app/package.xml && sf project deploy start --metadata-dir app --single-package --wait 10)
rm -rf /tmp/app

echo "== 3. Salesforce's sign-in to CivicLoop, and the named credential"
api named-credentials/external-credentials -X POST -d @- > /dev/null << JSON || echo "(already there)"
{"developerName": "CivicLoop", "masterLabel": "CivicLoop", "authenticationProtocol": "Oauth",
 "authenticationProtocolVariant": "ClientCredentialsClientSecret",
 "parameters": [{"parameterName": "AuthProviderUrl", "parameterType": "AuthProviderUrl", "parameterValue": "https://$address/oauth/token"},
                {"parameterName": "Scope", "parameterType": "OauthScope", "parameterValue": "events:crm"}],
 "principals": [{"principalName": "CivicLoop", "principalType": "NamedPrincipal", "sequenceNumber": 1}]}
JSON
api named-credentials/credential -X PUT -d @- > /dev/null << JSON || api named-credentials/credential -X POST -d @- > /dev/null << JSON2
{"externalCredential": "CivicLoop", "principalName": "CivicLoop", "principalType": "NamedPrincipal", "authenticationProtocol": "Oauth",
 "credentials": {"clientId": {"value": "salesforce", "encrypted": false}, "clientSecret": {"value": "$EVENTS_CLIENT_SECRET", "encrypted": true}}}
JSON
{"externalCredential": "CivicLoop", "principalName": "CivicLoop", "principalType": "NamedPrincipal", "authenticationProtocol": "Oauth",
 "credentials": {"clientId": {"value": "salesforce", "encrypted": false}, "clientSecret": {"value": "$EVENTS_CLIENT_SECRET", "encrypted": true}}}
JSON2
api named-credentials/named-credential-setup -X POST -d @- > /dev/null << JSON || echo "(already there)"
{"developerName": "CivicLoop", "masterLabel": "CivicLoop", "type": "SecuredEndpoint", "calloutUrl": "https://$address",
 "externalCredentials": [{"developerName": "CivicLoop"}],
 "calloutOptions": {"allowMergeFieldsInBody": false, "allowMergeFieldsInHeader": false, "generateAuthorizationHeader": true}}
JSON

echo "== 4. Let agents use it, and make $user an agent"
q() { api "query?q=$(jq -rn --arg s "$1" '$s|@uri')" | jq -r '.records[0].Id // empty'; }
agent=$(q "SELECT Id FROM PermissionSet WHERE Name = 'CivicLoop_Agent'")
principal=$(q "SELECT Id FROM ExternalCredentialParameter WHERE ParameterType = 'NamedPrincipal' AND ExternalCredential.DeveloperName = 'CivicLoop'")
api sobjects/SetupEntityAccess -X POST -d "{\"ParentId\": \"$agent\", \"SetupEntityId\": \"$principal\"}" > /dev/null 2>&1 || true
sf org assign permset --name CivicLoop_Agent --name CivicLoop_Integration > /dev/null 2>&1 || true

echo "== Done. For the server's .env:"
echo "CRM_BASE_URL=$instance"
echo "CRM_CLIENT_ID=$(sf org list metadata --metadata-type ConnectedApp --json > /dev/null; sf data query --use-tooling-api --query "SELECT Id FROM ConnectedApplication WHERE Name = 'CivicLoop Integration'" --json | jq -r '.result.records[0].Id // "see Setup, App Manager"')"
