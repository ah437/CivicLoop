"""Database pool and migrations."""

import hashlib
import os
import pathlib
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

MIGRATIONS = pathlib.Path(os.environ.get("MIGRATIONS_DIR", pathlib.Path(__file__).parents[2] / "db" / "migrations"))
_LOCK = 311_000_001


def make_pool(url: str, size: int = 10) -> ConnectionPool:
    return ConnectionPool(url, min_size=1, max_size=size, timeout=10, open=True,
                          kwargs={"row_factory": dict_row, "options": "-c statement_timeout=15000 -c timezone=UTC"})


@contextmanager
def transaction(pool: ConnectionPool) -> Iterator[psycopg.Connection]:
    with pool.connection() as conn, conn.transaction():
        yield conn


def migrate(url: str, folder: pathlib.Path = MIGRATIONS) -> list[str]:
    """Apply new migrations in order. An edited old migration stops the run."""
    applied = []
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (_LOCK,))
        conn.execute("""CREATE TABLE IF NOT EXISTS public.schema_migration (
            name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())""")
        done: dict[str, str] = dict(conn.execute("SELECT name, sha256 FROM public.schema_migration").fetchall())
        for path in sorted(folder.glob("*.sql")):
            text = path.read_text(encoding="utf-8")
            digest = hashlib.sha256(text.encode()).hexdigest()
            if path.name in done:
                if done[path.name] != digest:
                    raise RuntimeError(f"{path.name} was edited after it was applied; add a new migration instead")
                continue
            with conn.transaction():
                conn.execute(text)  # type: ignore[call-overload]
                conn.execute("INSERT INTO public.schema_migration (name, sha256) VALUES (%s, %s)", (path.name, digest))
            applied.append(path.name)
    return applied
