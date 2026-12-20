"""ServiceNow: the division's work order. Uses the Table API on one custom table.

See docs/integrations/servicenow.md for the table definition.
"""

from typing import Any

import httpx

from ..config import SystemSettings
from .base import CallResult, DeliveryError, OAuthClient

CANCELLED_BY_CIVICLOOP = "4"


class ServiceNowClient(OAuthClient):
    token_path = "/oauth_token.do"

    def __init__(self, settings: SystemSettings, timeout: float, table: str = "u_civicloop_work_order",
                 transport: httpx.BaseTransport | None = None):
        super().__init__(settings, timeout, transport)
        self._path = f"/api/now/table/{table}"

    def deliver(self, operation: str, p: dict[str, Any]) -> CallResult:
        if operation == "create_order":
            return self._create(p)
        if operation == "cancel_order":
            return self._cancel(p)
        raise DeliveryError("UNKNOWN", f"No ServiceNow operation is called {operation}", retry=False)

    def _find(self, correlation_id: str) -> dict[str, Any] | None:
        r = self.call("GET", self._path, params={
            "sysparm_query": f"correlation_id={correlation_id}", "sysparm_limit": "1",
            "sysparm_fields": "sys_id,state,correlation_id"})
        rows = r.json()["result"]
        if not rows:
            return None
        # By default ServiceNow ignores a filter on a field it does not know and returns
        # any row. Trusting that row would attach our request to someone else's order.
        if rows[0].get("correlation_id") != correlation_id:
            raise DeliveryError("CONTRACT", "ServiceNow ignored the correlation_id filter; check the table's fields",
                                retry=False, http_status=r.status_code)
        return rows[0]

    def _create(self, p: dict[str, Any]) -> CallResult:
        # Look first. If an earlier reply was lost, the order is already there.
        if row := self._find(p["correlation_id"]):
            return CallResult(200, row["sys_id"])
        # Lets us give the team's name. Without it ServiceNow expects the group's sys_id and saves nothing.
        r = self.call("POST", self._path, params={"sysparm_input_display_value": "true"}, json={
            "correlation_id": p["correlation_id"],
            "correlation_display": "CivicLoop 311",
            "short_description": p["request_type"],
            "assignment_group": p["assignment_group"],
            "u_reference": p["reference"],
            "u_location": p["location_key"],
            "u_trace_id": p["trace_id"],
            "work_notes": p["reason"],
        })
        row = r.json()["result"]
        # ServiceNow ignores field names it does not know, so check the key was really saved.
        if row.get("correlation_id") != p["correlation_id"]:
            raise DeliveryError("CONTRACT", "ServiceNow did not save correlation_id; check the table's fields",
                                retry=False, http_status=r.status_code)
        return CallResult(r.status_code, row["sys_id"])

    def _cancel(self, p: dict[str, Any]) -> CallResult:
        row = self._find(p["correlation_id"])
        if not row:
            raise DeliveryError("NOT_FOUND", f"No work order has the key {p['correlation_id']}", retry=False, http_status=404)
        r = self.call("PATCH", f"{self._path}/{row['sys_id']}",
                      json={"state": CANCELLED_BY_CIVICLOOP, "work_notes": p["reason"]})
        return CallResult(r.status_code, row["sys_id"])

    def ping(self) -> None:
        self.call("GET", self._path, params={"sysparm_limit": "1", "sysparm_fields": "sys_id"})

    def snapshot(self) -> dict[str, dict[str, Any]]:
        """Every work order we created, by correlation key."""
        found: dict[str, dict[str, Any]] = {}
        step, offset = 500, 0
        while True:
            rows = self.call("GET", self._path, params={
                "sysparm_query": "correlation_idSTARTSWITHCL-^ORDERBYcorrelation_id", "sysparm_limit": str(step),
                "sysparm_offset": str(offset), "sysparm_fields": "sys_id,state,correlation_id"}).json()["result"]
            for row in rows:
                found.setdefault(row["correlation_id"], {"state": row["state"], "copies": 0})["copies"] += 1
            if len(rows) < step:
                return found
            offset += step
