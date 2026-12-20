"""Writes .env with strong random secrets. Never overwrites an existing file."""

import pathlib
import secrets
import sys

root = pathlib.Path(__file__).parents[1]
target = root / ".env"
if target.exists():
    sys.exit(".env already exists; delete it first if you want new secrets")
lines = [line.replace("=CHANGE", "=" + secrets.token_urlsafe(32)) if line.endswith("=CHANGE") else line
         for line in (root / ".env.example").read_text(encoding="utf-8").splitlines()]
target.write_text("\n".join(lines) + "\n", encoding="utf-8")
target.chmod(0o600)
print("wrote .env; the operations password is the CONSOLE_PASSWORD line")
