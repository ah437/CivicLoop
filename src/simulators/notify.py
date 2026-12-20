"""Sends events to CivicLoop the way the real systems would: signed, and repeated until answered."""

import heapq
import itertools
import logging
import threading
import time
from collections.abc import Callable
from typing import Any

import httpx

logger = logging.getLogger("simulators")


class Notifier:
    def __init__(self, base_url: str, credentials: dict[str, tuple[str, str]], transport: httpx.BaseTransport | None = None):
        self._http = httpx.Client(base_url=base_url, timeout=10, transport=transport)
        self._credentials, self._tokens = credentials, {}  # type: ignore[var-annotated]
        self._queue: list[tuple[float, int, Callable[[], Any]]] = []
        self._n, self._wake, self._stop = itertools.count(), threading.Condition(), False
        self._threads = [threading.Thread(target=self._run, daemon=True) for _ in range(4)]
        for t in self._threads:
            t.start()

    def later(self, seconds: float, job: Callable[[], Any]) -> None:
        with self._wake:
            heapq.heappush(self._queue, (time.monotonic() + seconds, next(self._n), job))
            self._wake.notify()

    def _run(self) -> None:
        while True:
            with self._wake:
                while not self._stop and (not self._queue or self._queue[0][0] > time.monotonic()):
                    self._wake.wait(self._queue[0][0] - time.monotonic() if self._queue else None)
                if self._stop:
                    return
                _, _, job = heapq.heappop(self._queue)
            try:
                job()
            except Exception:  # noqa: BLE001
                logger.exception("scheduled step failed")

    def _token(self, system: str) -> str:
        token, renew = self._tokens.get(system, (None, 0))
        if not token or time.monotonic() > renew:
            client_id, secret = self._credentials[system]
            r = self._http.post("/oauth/token", data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": secret})
            r.raise_for_status()
            token = r.json()["access_token"]
            self._tokens[system] = (token, time.monotonic() + r.json()["expires_in"] - 60)
        return token

    def post(self, system: str, path: str, body: dict[str, Any], attempt: int = 1) -> dict[str, Any] | None:
        """Deliver once. If there is no clear answer, try the same message again later."""
        try:
            r = self._http.post(path, json=body, headers={"Authorization": f"Bearer {self._token(system)}"})
            if r.status_code == 401:
                self._tokens.pop(system, None)
            if r.status_code == 200:
                return r.json()
            problem = f"{r.status_code} {r.text[:200]}"
            again = r.status_code in (401, 404, 429) or r.status_code >= 500
        except httpx.HTTPError as e:
            problem, again = type(e).__name__, True
        logger.warning("event not accepted: %s (attempt %s, %s)", problem, attempt, body["message_id"])
        if again and attempt < 8:
            self.later(min(30, 0.5 * 2**attempt), lambda: self.post(system, path, body, attempt + 1))
        return None

    def close(self) -> None:
        with self._wake:
            self._stop = True
            self._wake.notify_all()
        self._http.close()
