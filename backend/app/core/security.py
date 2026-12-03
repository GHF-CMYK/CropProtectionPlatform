"""Password and session-token primitives.

Formats intentionally match the legacy implementation so migrated credentials
and sessions keep working:

    password hash: "{iterations}${salt_hex}${digest_hex}"
    session hash:  "sha256${digest_hex}"
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

PASSWORD_ITERATIONS = 120_000
PASSWORD_SALT_BYTES = 16
SESSION_TOKEN_PREFIX = "sha256"


def hash_password(password: str, iterations: int = PASSWORD_ITERATIONS) -> str:
    salt = secrets.token_bytes(PASSWORD_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, iterations)
    return f"{iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        iterations_raw, salt_hex, digest_hex = str(stored).split("$", 2)
        iterations = int(iterations_raw)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    safe = str(token or "").strip()
    if not safe:
        return ""
    digest = hashlib.sha256(safe.encode("utf-8")).hexdigest()
    return f"{SESSION_TOKEN_PREFIX}${digest}"
