from cryptography.fernet import Fernet

from app.core.config import settings
from app.core.security import (
    constant_time_compare,
    decrypt,
    encrypt,
    verify_dashboard_password,
)


def test_constant_time_compare() -> None:
    assert constant_time_compare("secret", "secret") is True
    assert constant_time_compare("secret", "other") is False


def test_verify_dashboard_password(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dashboard_password", "s3cret")

    assert verify_dashboard_password("s3cret") is True
    assert verify_dashboard_password("wrong") is False


def test_encrypt_decrypt_round_trip(monkeypatch) -> None:
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())

    token = encrypt("bot-token")

    assert token != "bot-token"
    assert decrypt(token) == "bot-token"


def test_decrypt_invalid_token_returns_empty(monkeypatch) -> None:
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())

    assert decrypt("not-a-token") == ""
