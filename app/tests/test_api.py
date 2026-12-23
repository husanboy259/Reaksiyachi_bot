import asyncio
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from app.database.session import polling_lock
from app.main import (
    _health_port,
    _keep_alive_interval,
    _keep_alive_url,
    _keep_awake,
    _polling_lock_key,
    app,
)


def test_health_port_from_render_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PORT", raising=False)
    assert _health_port() is None

    monkeypatch.setenv("PORT", "10000")
    assert _health_port() == 10000

    monkeypatch.setenv("PORT", "invalid")
    assert _health_port() is None


def test_keep_alive_url_from_render_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("KEEP_ALIVE_URL", raising=False)
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    assert _keep_alive_url() is None

    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://example.onrender.com/")
    assert _keep_alive_url() == "https://example.onrender.com/healthz"

    monkeypatch.setenv("KEEP_ALIVE_URL", "https://custom.example.com/")
    assert _keep_alive_url() == "https://custom.example.com/healthz"


def test_keep_alive_interval_clamps_invalid_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("KEEP_ALIVE_INTERVAL", raising=False)
    assert _keep_alive_interval() == 120.0

    monkeypatch.setenv("KEEP_ALIVE_INTERVAL", "5")
    assert _keep_alive_interval() == 30.0

    monkeypatch.setenv("KEEP_ALIVE_INTERVAL", "invalid")
    assert _keep_alive_interval() == 120.0


async def test_keep_awake_pings_healthz(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeAsyncClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.urls: list[str] = []

        async def __aenter__(self) -> "FakeAsyncClient":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, url: str) -> SimpleNamespace:
            self.urls.append(url)
            return SimpleNamespace(status_code=200)

    client = FakeAsyncClient()
    monkeypatch.setattr("app.main.httpx.AsyncClient", lambda *a, **k: client)
    task = asyncio.create_task(_keep_awake("https://example.onrender.com/healthz", 0.01))
    await asyncio.sleep(0.03)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert client.urls


def test_polling_lock_key_is_stable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.main.settings", SimpleNamespace(bot_token_list=["123456:token-a"])
    )
    first = _polling_lock_key()
    assert first == _polling_lock_key()
    assert 0 < first < (1 << 63)

    monkeypatch.setattr(
        "app.main.settings", SimpleNamespace(bot_token_list=["123456:token-b"])
    )
    assert _polling_lock_key() != first

    monkeypatch.setattr("app.main.settings", SimpleNamespace(bot_token_list=[]))
    assert _polling_lock_key() == 0


async def test_polling_lock_is_noop_on_sqlite(session) -> None:
    async with polling_lock(1):
        pass


async def test_healthz_is_public() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    "path",
    ["/", "/login", "/reactions", "/chats", "/settings", "/api/overview"],
)
async def test_web_management_routes_removed(path: str) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(path)
    assert response.status_code == 404
