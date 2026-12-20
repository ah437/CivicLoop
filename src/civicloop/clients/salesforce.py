"""Salesforce: the resident's case. Uses the REST API and six custom Case fields.

See docs/integrations/salesforce.md for the field list.
"""

from typing import Any

import httpx

from ..config import SystemSettings
from .base import CallResult, DeliveryError, OAuthClient


class SalesforceClient(OAuthClient):
    token_path = "/services/oauth2/token"

    def __init__(self, settings: SystemSettings, timeout: float, api_version: str = "v62.0",
                 transport: httpx.BaseTransport | None = None):
        super().__init__(settings, timeout, transport)
        self._data = f"/services/data/{api_version}"

    def deliver(self, operation: str, p: dict[str, Any]) -> CallResult:
        if operation != "update_case":
            raise DeliveryError("UNKNOWN", f"No Salesforce operation is called {operation}", retry=False)
        # A PATCH with the whole state gives the same result however often it is sent.
        r = self.call("PATCH", f"{self._data}/sobjects/Case/{p['crm_case_id']}", json={
            "Status": p["status"],
            "CivicLoop_Reference__c": p["reference"],
            "CivicLoop_Division__c": p["division"],
            "CivicLoop_Outcome__c": p["outcome_code"],
            "CivicLoop_Outcome_Note__c": p["outcome_note"],
            "CivicLoop_Linked_To__c": p["linked_to"],
            "CivicLoop_Needs_Review__c": p["needs_review"],
        })
        return CallResult(r.status_code, p["crm_case_id"])

    def _error(self, r: httpx.Response) -> DeliveryError:
        # Salesforce uses 400 and 403 for two problems that go away by themselves.
        for code, kind in (("UNABLE_TO_LOCK_ROW", "BUSY"), ("REQUEST_LIMIT_EXCEEDED", "BUSY")):
            if code in r.text:
                return DeliveryError(kind, f"Salesforce is busy ({code})", retry=True, http_status=r.status_code,
                                     retry_after=900 if code == "REQUEST_LIMIT_EXCEEDED" else None)
        return super()._error(r)

    def ping(self) -> None:
        # The list of resources needs only API access, unlike /limits, which needs View Setup.
        self.call("GET", f"{self._data}/")

    def snapshot(self) -> dict[str, dict[str, Any]]:
        """Every case we have touched, by reference. Follows pages until done."""
        found: dict[str, dict[str, Any]] = {}
        q = ("SELECT Id, Status, CivicLoop_Reference__c, CivicLoop_Outcome__c, CivicLoop_Division__c "
             "FROM Case WHERE CivicLoop_Reference__c != null")
        r = self.call("GET", f"{self._data}/query", params={"q": q}).json()
        while True:
            for rec in r["records"]:
                found[rec["CivicLoop_Reference__c"]] = {
                    "status": rec["Status"], "outcome": rec["CivicLoop_Outcome__c"], "division": rec["CivicLoop_Division__c"]}
            if r.get("done", True):
                return found
            r = self.call("GET", r["nextRecordsUrl"]).json()
