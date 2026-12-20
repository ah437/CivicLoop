"""Shared HTTP behaviour: sign-in, timeouts, and sorting failures into retry or stop."""

import threading
import time
from dataclasses import dataclass
from typing import Any

import httpx

from ..config import SystemSettings
from ..log import trace_id


class DeliveryError(Exception):
    """`retry` says whether the same call could work later without anyone changing anything."""

    def __init__(self, kind: str, message: str, *, retry: bool, http_status: int | None = None,
                 retry_after: float | None = None):
        super().__init__(message)
        self.kind, self.retry, self.http_status, self.retry_after = kind, retry, http_status, retry_after


@dataclass(frozen=True)
class CallResult:
    http_status: int
    external_id: str | None = None


class OAuthClient:
    """OAuth 2.0 client credentials. Keeps one token and renews it before it expires."""

    token_path = "/oauth/token"

    def __init__(self, settings: SystemSettings, timeout: float, transport: httpx.BaseTransport | None = None):
        self._s = settings
        self._http = httpx.Client(base_url=settings.base_url, timeout=timeout, transport=transport,
                                  headers={"Accept": "application/json"})
        self._token: str | None = None
        self._renew_at = 0.0
        self._lock = threading.Lock()

    def close(self) -> None:
        self._http.close()

    def deliver(self, operation: str, p: dict[str, Any]) -> CallResult:
        raise NotImplementedError

    def snapshot(self) -> dict[str, dict[str, Any]]:
        raise NotImplementedError

    def ping(self) -> None:
        """One cheap signed call, for the health check."""
        raise NotImplementedError

    def _access_token(self) -> str:
        with self._lock:
            if self._token and time.monotonic() < self._renew_at:
                return self._token
            r = self._send("POST", self.token_path, data={
                "grant_type": "client_credentials", "client_id": self._s.client_id,
                "client_secret": self._s.client_secret})
            if r.status_code >= 500 or r.status_code == 429:
                raise self._error(r)
            if r.status_code != 200:
                # A wrong secret will not fix itself, so stop and ask a person.
                raise DeliveryError("SIGN_IN", f"Sign-in was refused ({r.status_code})", retry=False,
                                    http_status=r.status_code)
            body = r.json()
            self._token = body["access_token"]
            self._renew_at = time.monotonic() + max(30, int(body.get("expires_in", 1800)) - 60)
            return self._token

    def _send(self, method: str, url: str, **kw: Any) -> httpx.Response:
        try:
            return self._http.request(method, url, **kw)
        except httpx.TimeoutException as e:
            # The other system may have done the work. Every operation is safe to repeat.
            raise DeliveryError("TIMEOUT", f"No reply in time ({type(e).__name__})", retry=True) from e
        except httpx.TransportError as e:
            raise DeliveryError("NETWORK", f"Could not connect ({type(e).__name__})", retry=True) from e

    def call(self, method: str, url: str, **kw: Any) -> httpx.Response:
        """Make a signed call. A refused token is renewed once before giving up."""
        for attempt in (1, 2):
            headers = {"Authorization": f"Bearer {self._access_token()}"}
            if trace_id.get():
                headers["X-Trace-Id"] = str(trace_id.get())
            r = self._send(method, url, headers=headers, **kw)
            if r.status_code != 401:
                break
            self._token = None
            if attempt == 2:
                raise DeliveryError("SIGN_IN", "A new token was refused too", retry=False, http_status=401)
        if r.status_code >= 400:
            raise self._error(r)
        return r

    def _error(self, r: httpx.Response) -> DeliveryError:
        text = r.text[:300]
        if r.status_code == 429:
            wait = r.headers.get("Retry-After", "")
            return DeliveryError("BUSY", "The system asked us to slow down", retry=True, http_status=429,
                                 retry_after=float(wait) if wait.isdigit() else None)
        if r.status_code >= 500:
            return DeliveryError("UNAVAILABLE", f"The system answered {r.status_code}", retry=True,
                                 http_status=r.status_code)
        return DeliveryError("REFUSED", f"The system refused the data ({r.status_code}): {text}", retry=False,
                             http_status=r.status_code)
