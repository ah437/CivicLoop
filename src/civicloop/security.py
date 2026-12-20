"""Secrets, tokens and permissions. No password or key is ever stored in plain text."""

import base64
import hashlib
import hmac
import secrets
import time
from typing import Any

import jwt

ISSUER = "civicloop"
_N, _R, _P = 2**14, 8, 1


def hash_secret(secret: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(secret.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${base64.b64encode(salt).decode()}${base64.b64encode(key).decode()}"


def check_secret(secret: str, stored: str) -> bool:
    try:
        _, n, salt, key = stored.split("$")
        made = hashlib.scrypt(secret.encode(), salt=base64.b64decode(salt), n=int(n), r=_R, p=_P, dklen=32)
        return hmac.compare_digest(made, base64.b64decode(key))
    except (ValueError, TypeError):
        return False


# Checked when a name is unknown, so a wrong name takes as long as a wrong password.
DUMMY_HASH = hash_secret(secrets.token_hex(16))


def make_token(key: str, subject: str, audience: str, minutes: int, **claims: Any) -> str:
    now = int(time.time())
    return jwt.encode({"iss": ISSUER, "sub": subject, "aud": audience, "iat": now,
                       "exp": now + minutes * 60, "jti": secrets.token_hex(8), **claims}, key, algorithm="HS256")


def read_token(keys: tuple[str | None, ...], token: str, audience: str) -> dict[str, Any] | None:
    """Accept a token signed with any of `keys`, so the key can be changed without signing everyone out."""
    for key in filter(None, keys):
        try:
            return jwt.decode(token, key, algorithms=["HS256"], audience=audience, issuer=ISSUER,
                              options={"require": ["exp", "sub", "aud", "iss"]})
        except jwt.PyJWTError:
            continue
    return None
