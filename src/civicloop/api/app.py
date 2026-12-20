"""Builds the application: routes, error format, logging and security headers."""

import pathlib
import re
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import psycopg
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg_pool import PoolTimeout
from starlette.exceptions import HTTPException

from .. import __version__, config, log
from ..db import make_pool
from ..errors import Problem
from . import console, events, public

logger = log.get("civicloop.api")
MAX_BODY = 64 * 1024
_TRACE = re.compile(r"^[A-Za-z0-9-]{8,64}$")
_CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
# The generated API page needs scripts from a public library host.
_CSP_DOCS = ("default-src 'self'; img-src 'self' data: https://fastapi.tiangolo.com; "
             "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
             "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; frame-ancestors 'none'")

DESCRIPTION = """
Keeps one 311 request in step between a CRM (Salesforce) and a work-order system (ServiceNow).

**Independent student project. Not affiliated with the City of Toronto. All requests are simulated.**

* Applications get a token from `POST /oauth/token` and send it as a bearer token.
* Errors use `application/problem+json`. Rely on `code`, not on the text.
* Sending the same `message_id` again is safe and returns the first answer.
"""


class RequestContext:
    """Gives each call an id, logs it once, limits its size and adds security headers."""

    def __init__(self, app: Any):
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.decode("latin1"): v.decode("latin1") for k, v in scope["headers"]}
        call_id = uuid.uuid4().hex[:16]
        log.http_request_id.set(call_id)
        given = headers.get("x-trace-id", "")
        log.trace_id.set(given if _TRACE.match(given) else None)
        start, status = time.perf_counter(), 500
        path = scope["path"]

        async def send_with_headers(message: Any) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                csp = _CSP_DOCS if path == "/api-docs" else _CSP
                message["headers"] = [*message["headers"], *((k.encode(), v.encode()) for k, v in {
                    "x-request-id": call_id, "x-content-type-options": "nosniff", "referrer-policy": "same-origin",
                    "content-security-policy": csp, "x-frame-options": "DENY",
                    **({"cache-control": "no-store"} if not path.startswith("/assets") else {})}.items())]
            await send(message)

        try:
            length = headers.get("content-length", "0")
            chunked = headers.get("transfer-encoding", "").lower() == "chunked"
            if chunked or not length.isdigit() or int(length) > MAX_BODY:
                problem = Problem(413, "too_large", "Message too large", f"Send at most {MAX_BODY} bytes with a Content-Length")
                await _problem(problem)(scope, receive, send_with_headers)
            else:
                await self.app(scope, receive, send_with_headers)
        finally:
            if path != "/healthz":
                logger.info("http", extra={"method": scope["method"], "path": path, "status": status,
                                           "duration_ms": round((time.perf_counter() - start) * 1000)})


def _problem(p: Problem) -> JSONResponse:
    headers = {"Retry-After": str(p.extra["retry_after"])} if "retry_after" in p.extra else {}
    if p.status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(jsonable_encoder(p.body()), p.status, headers, media_type="application/problem+json")


def create_app(settings: config.Settings | None = None) -> FastAPI:
    s = settings or config.load()
    log.setup()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.pool = make_pool(s.database_url)
        logger.info("api started", extra={"version": __version__, "demo_mode": s.demo_mode})
        yield
        app.state.pool.close()

    app = FastAPI(title="CivicLoop 311 API", version=__version__, description=DESCRIPTION, lifespan=lifespan,
                  docs_url="/api-docs", redoc_url=None, openapi_url="/openapi.json")
    app.state.settings = s

    @app.exception_handler(Problem)
    def on_problem(_: Request, e: Problem) -> JSONResponse:
        logger.warning("refused", extra={"code": e.code, "detail": e.detail, "status": e.status})
        return _problem(e)

    @app.exception_handler(RequestValidationError)
    def on_invalid(_: Request, e: RequestValidationError) -> JSONResponse:
        fields = [{"field": ".".join(str(x) for x in err["loc"][1:]), "problem": err["msg"]} for err in e.errors()]
        logger.warning("refused", extra={"code": "invalid_message", "fields": fields})
        return _problem(Problem(422, "invalid_message", "The message does not match the contract",
                                "Check the listed fields", fields=fields))

    @app.exception_handler(HTTPException)
    def on_http(_: Request, e: HTTPException) -> JSONResponse:
        return _problem(Problem(e.status_code, "http_error", "Request failed", str(e.detail)))

    @app.exception_handler(psycopg.errors.RaiseException)
    def on_rule(_: Request, e: psycopg.Error) -> JSONResponse:
        return _problem(Problem(409, "rule_in_database", "The database refused the change", e.diag.message_primary or ""))

    @app.exception_handler(PoolTimeout)
    @app.exception_handler(psycopg.OperationalError)
    def on_database_down(_: Request, e: Exception) -> JSONResponse:
        logger.error("database unavailable", extra={"detail": str(e)[:200]})
        return _problem(Problem(503, "database_unavailable", "Try again soon", "The database is not answering",
                                retry_after=10))

    @app.exception_handler(Exception)
    def on_bug(_: Request, e: Exception) -> JSONResponse:
        logger.error("unexpected error", exc_info=e)
        return _problem(Problem(500, "unexpected", "Something went wrong", "The error was logged. Quote the X-Request-Id header"))

    app.include_router(events.router)
    app.include_router(public.router)
    app.include_router(console.router)
    web = pathlib.Path(s.web_dir)
    if web.is_dir():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    app.add_middleware(RequestContext)
    return app
