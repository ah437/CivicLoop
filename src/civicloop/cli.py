"""Commands for setup and daily work. Run `civicloop --help`."""

import argparse
import getpass
import os
import secrets
import sys

import psycopg

from . import __version__, log, security
from .db import migrate

CLIENTS = {
    "crm-simulator": ("Simulated Salesforce", ["events:crm"], "SIM_CRM_EVENT_SECRET"),
    "work-simulator": ("Simulated ServiceNow", ["events:work"], "SIM_WORK_EVENT_SECRET"),
}


def _admin_url() -> str:
    url = os.environ.get("ADMIN_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Set ADMIN_DATABASE_URL to a connection that may change the schema")
    return url


def save_client(conn: psycopg.Connection, client_id: str, description: str, scopes: list[str], secret: str) -> None:
    conn.execute("""INSERT INTO sec.api_client (client_id, description, secret_hash, scopes) VALUES (%s, %s, %s, %s)
        ON CONFLICT (client_id) DO UPDATE SET secret_hash = excluded.secret_hash, scopes = excluded.scopes, active = true""",
                 (client_id, description, security.hash_secret(secret), scopes))


def save_operator(conn: psycopg.Connection, username: str, role: str, password: str) -> None:
    if len(password) < 12:
        sys.exit("Use a password of at least 12 characters")
    conn.execute("""INSERT INTO sec.operator (username, password_hash, role) VALUES (%s, %s, %s)
        ON CONFLICT (username) DO UPDATE SET password_hash = excluded.password_hash, role = excluded.role,
            active = true, failed_attempts = 0, locked_until = NULL""", (username, security.hash_secret(password), role))


def save_login(conn: psycopg.Connection, name: str, group: str, password: str) -> None:
    """A database login that belongs to one access group."""
    from psycopg import sql
    exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (name,)).fetchone()
    conn.execute(sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(
        sql.SQL("ALTER" if exists else "CREATE"), sql.Identifier(name), sql.Literal(password)))
    conn.execute(sql.SQL("GRANT {} TO {}").format(sql.Identifier(group), sql.Identifier(name)))


def setup(url: str, env: dict[str, str]) -> None:
    """Everything a new environment needs. Safe to run again."""
    for name in migrate(url):
        print("applied", name)
    with psycopg.connect(url) as conn:
        for name, group, variable in (("civicloop_app", "cl_app", "APP_DB_PASSWORD"), ("civicloop_report", "cl_report", "REPORT_DB_PASSWORD")):
            if env.get(variable):
                save_login(conn, name, group, env[variable])
                print("database login ready:", name)
        for client_id, (description, scopes, variable) in CLIENTS.items():
            if env.get(variable):
                save_client(conn, client_id, description, scopes, env[variable])
                print("application ready:", client_id)
        if env.get("CONSOLE_PASSWORD"):
            save_operator(conn, env.get("CONSOLE_USER", "operator"), "operator", env["CONSOLE_PASSWORD"])
            print("console user ready:", env.get("CONSOLE_USER", "operator"))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="civicloop", description="CivicLoop 311 setup and operations")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("setup", help="migrate the database and create logins from the environment")
    sub.add_parser("migrate", help="apply new database migrations")
    sub.add_parser("worker", help="send messages, check health, compare systems")
    sub.add_parser("reconcile", help="compare our records with both systems once")
    c = sub.add_parser("create-client", help="create or renew an application; prints its secret once")
    c.add_argument("client_id")
    c.add_argument("--scope", action="append", required=True, choices=["events:crm", "events:work", "requests:read", "metrics:read"])
    c.add_argument("--description", default="Created from the command line")
    o = sub.add_parser("create-operator", help="create or reset a console user; asks for the password")
    o.add_argument("username")
    o.add_argument("--role", choices=["viewer", "operator"], default="viewer")
    d = sub.add_parser("disable-operator", help="end a console user's access at once")
    d.add_argument("username")
    r = sub.add_parser("replay", help="send a parked message again")
    r.add_argument("outbox_id", type=int)
    od = sub.add_parser("load-open-data", help="load counts from data/*.csv for the real-outcomes page")
    od.add_argument("--folder", default="data")
    pr = sub.add_parser("process-test", help="run the same cases through the current and the proposed rules")
    pr.add_argument("--cases", type=int, default=2000)
    pr.add_argument("--seed", type=int, default=311)
    sub.add_parser("sample-data", help="add labelled sample rows, so the report has something to show")
    sub.add_parser("wording-results", help="show what real people answered in the online wording test")
    a = p.parse_args(argv)

    if a.command == "setup":
        return setup(_admin_url(), dict(os.environ))
    if a.command == "migrate":
        return print("\n".join(migrate(_admin_url())) or "already up to date")
    if a.command in ("worker", "reconcile"):
        from . import config, reconcile, worker
        from .db import make_pool
        log.setup()
        s = config.load()
        pool = make_pool(s.database_url)
        if a.command == "worker":
            worker.run(pool, s, threads=int(os.environ.get("WORKER_THREADS", "3")),
                       reconcile_seconds=float(os.environ.get("RECONCILE_SECONDS", "900")))
        else:
            faults = sum(len(x["differences"]) for x in reconcile.run(pool, worker.make_clients(s)).values())
            pool.close()
            sys.exit(1 if faults else 0)
        return pool.close()

    failure = None    # exit only after the connection closes: leaving early would undo the change
    with psycopg.connect(_admin_url()) as conn:
        if a.command == "create-client":
            secret = secrets.token_urlsafe(32)
            save_client(conn, a.client_id, a.description, a.scope, secret)
            print(f"client_id={a.client_id}\nclient_secret={secret}\nThis secret is shown once.")
        elif a.command == "create-operator":
            save_operator(conn, a.username, a.role, getpass.getpass("Password (12 characters or more): "))
            print("ready:", a.username)
        elif a.command == "disable-operator":
            n = conn.execute("UPDATE sec.operator SET active = false WHERE username = %s", (a.username,)).rowcount
            failure = None if n else f"no user called {a.username}"
        elif a.command == "replay":
            from .outbox import replay
            failure = None if replay(conn, a.outbox_id, f"cli:{getpass.getuser()}") else "that message is not parked"
        elif a.command == "load-open-data":
            from .opendata import load
            print("\n".join(load.load_folder(conn, a.folder)))
        elif a.command == "process-test":
            from . import process_test
            print(process_test.run(conn, a.cases, a.seed))
        elif a.command == "wording-results":
            from . import wording_test
            print(wording_test.results(conn))
        elif a.command == "sample-data":
            from . import sample_data
            print(sample_data.load(conn))
    if failure:
        sys.exit(failure)


if __name__ == "__main__":
    main()
