"""Shared pieces of the API: who is calling, what they may do, and how often."""

import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from typing import Annotated, Any

import psycopg
from fastapi import Depends, Header, Request
from psycopg_pool import ConnectionPool

from .. import security
from ..config import Settings
from ..errors import Problem

COOKIE = "civicloop_session"
CSRF_HEADER = "X-CivicLoop-Request"


def settings(request: Request) -> Settings:
    return request.app.state.settings


def pool(request: Request) -> ConnectionPool:
    return request.app.state.pool


def connection(p: Annotated[ConnectionPool, Depends(pool)]) -> Iterator[psycopg.Connection]:
    with p.connection() as conn:
        yield conn


Config = Annotated[Settings, Depends(settings)]
Pool = Annotated[ConnectionPool, Depends(pool)]
Conn = Annotated[psycopg.Connection, Depends(connection)]


def client_with(scope: str) -> Callable[..., str]:
    """An application signed in with a token that carries `scope`."""

    def check(s: Config, authorization: Annotated[str, Header()] = "") -> str:
        kind, _, token = authorization.partition(" ")
        claims = security.read_token((s.signing_key, s.previous_signing_key), token, "api") if kind.lower() == "bearer" else None
        if not claims:
            raise Problem(401, "token_invalid", "Sign in first", "Send a valid bearer token from /oauth/token")
        if scope not in claims.get("scope", "").split():
            raise Problem(403, "scope_missing", "Not allowed", f"This token does not have the scope {scope}")
        return claims["sub"]

    return check


def operator(role: str = "viewer") -> Callable[..., dict[str, Any]]:
    """A person signed in to the console. The account is checked on every call,
    so switching someone off takes effect at once."""

    def check(request: Request, s: Config, conn: Conn) -> dict[str, Any]:
        claims = security.read_token((s.signing_key, s.previous_signing_key), request.cookies.get(COOKIE, ""), "console")
        row: dict[str, Any] | None = conn.execute(  # type: ignore[assignment]
            "SELECT username, role FROM sec.operator WHERE username = %s AND active",
            (claims["sub"],)).fetchone() if claims else None
        if not row:
            raise Problem(401, "not_signed_in", "Sign in first", "Your session has ended or was never started")
        if role == "operator" and row["role"] != "operator":
            raise Problem(403, "role_missing", "Not allowed", "Your account can look but not change anything")
        if request.method != "GET" and request.headers.get(CSRF_HEADER) != "1":
            raise Problem(403, "csrf", "Not allowed", f"Changes need the {CSRF_HEADER} header")
        return row

    return check


class RateLimit:
    """At most `count` calls per `seconds` for one caller. Kept in memory, so it is per process."""

    def __init__(self, count: int, seconds: float):
        self.count, self.seconds = count, seconds
        self._calls: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._calls) > 10_000:
                self._calls = {k: v for k, v in self._calls.items() if v and v[-1] > now - self.seconds}
            calls = self._calls.setdefault(key, deque())
            while calls and calls[0] <= now - self.seconds:
                calls.popleft()
            if len(calls) >= self.count:
                wait = int(calls[0] + self.seconds - now) + 1
                raise Problem(429, "too_many", "Too many requests", f"Try again in {wait} seconds", retry_after=wait)
            calls.append(now)


def limit(count: int, seconds: float) -> Callable[..., None]:
    bucket = RateLimit(count, seconds)

    def check(request: Request) -> None:
        bucket.check(request.client.host if request.client else "unknown")

    return check
