import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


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
