"""Security helpers: symmetric encryption and constant time comparisons.

The bot never stores Telegram user session strings or login codes. The only
secret that may live in the database is a bot token, which is encrypted at rest
using Fernet.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _derive_key(material: str) -> bytes:
    digest = hashlib.sha256(material.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def _fernet() -> Fernet:
    key = settings.encryption_key.strip()
    if not key:
        key = _derive_key(settings.secret_key).decode("ascii")
    return Fernet(key.encode("ascii") if isinstance(key, str) else key)


def encrypt(value: str) -> str:
    """Encrypt a plaintext string."""

    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    """Decrypt a value produced by :func:`encrypt`.

    Returns an empty string when the token is invalid or the key rotated.
    """

    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""


def constant_time_compare(first: str, second: str) -> bool:
    return hmac.compare_digest(first.encode("utf-8"), second.encode("utf-8"))


def verify_dashboard_password(candidate: str) -> bool:
    return constant_time_compare(candidate, settings.dashboard_password)


def make_login_token(user_id: int, *, ttl_seconds: int = 900) -> str:
    expires = int(time.time()) + ttl_seconds
    nonce = secrets.token_urlsafe(8)
    payload = f"{user_id}:{expires}:{nonce}"
    sig = hmac.new(
        settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    raw = f"{payload}:{sig}".encode()
    return base64.urlsafe_b64encode(raw).decode("ascii")


def verify_login_token(token: str) -> int | None:
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8")
        user_id_s, expires_s, nonce, sig = raw.rsplit(":", 3)
        payload = f"{user_id_s}:{expires_s}:{nonce}"
        expected = hmac.new(
            settings.secret_key.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not constant_time_compare(sig, expected):
            return None
        if int(expires_s) < int(time.time()):
            return None
        return int(user_id_s)
    except Exception:
        return None
