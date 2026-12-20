"""Setup and daily commands."""

import pathlib
import shutil

import psycopg
import pytest

from civicloop import cli, config, db


@pytest.mark.req("NFR-08")
def test_setup_can_run_again_and_stops_if_an_old_migration_was_edited(urls, tmp_path) -> None:
    assert db.migrate(urls.admin) == []
    for f in pathlib.Path("db/migrations").glob("*.sql"):
        shutil.copy(f, tmp_path)
    (tmp_path / "0001_reference.sql").write_text("-- changed")
    with pytest.raises(RuntimeError, match="edited after it was applied"):
        db.migrate(urls.admin, tmp_path)


@pytest.mark.req("NFR-05", "NFR-06")
def test_people_and_applications(urls, monkeypatch, capsys) -> None:
    monkeypatch.setenv("ADMIN_DATABASE_URL", urls.admin)
    cli.main(["create-client", "temporary", "--scope", "metrics:read"])
    secret = capsys.readouterr().out.split("client_secret=")[1].split()[0]
    with psycopg.connect(urls.admin) as c:
        [saved] = c.execute("SELECT secret_hash FROM sec.api_client WHERE client_id = 'temporary'").fetchone()
    assert len(secret) > 40 and secret not in saved
    monkeypatch.setattr("getpass.getpass", lambda _: "short")
    with pytest.raises(SystemExit, match="at least 12"):
        cli.main(["create-operator", "temp"])
    monkeypatch.setattr("getpass.getpass", lambda _: "long-enough-password")
    cli.main(["create-operator", "temp"])
    cli.main(["disable-operator", "temp"])
    with pytest.raises(SystemExit, match="no user called nobody"):
        cli.main(["disable-operator", "nobody"])
    with psycopg.connect(urls.admin) as c:
        assert c.execute("SELECT role, active FROM sec.operator WHERE username = 'temp'").fetchone() == ("viewer", False)


@pytest.mark.req("FR-12")
def test_replay_from_the_command_line_is_saved(api, play, urls, monkeypatch) -> None:
    """Defect 2: the command reported success and then undid its own change."""
    monkeypatch.setenv("ADMIN_DATABASE_URL", urls.admin)
    play.case()
    row = api.db.execute("UPDATE msg.outbox SET state = 'PARKED' WHERE target = 'WORK' RETURNING id").fetchone()
    cli.main(["replay", str(row["id"])])
    assert api.db.execute("SELECT state FROM msg.outbox WHERE id = %s", (row["id"],)).fetchone()["state"] == "PENDING"
    with pytest.raises(SystemExit, match="not parked"):
        cli.main(["replay", str(row["id"])])


@pytest.mark.req("NFR-05")
def test_the_program_will_not_start_with_a_weak_secret(world, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("SIGNING_KEY", "short")
    with pytest.raises(config.ConfigError, match="SIGNING_KEY"):
        config.load()
    key = tmp_path / "key"
    key.write_text("k" * 40 + "\n")
    monkeypatch.setenv("SIGNING_KEY_FILE", str(key))
    s = config.load()
    assert s.signing_key == "k" * 40 and "kkkk" not in repr(s) and s.crm.client_secret not in repr(s)
