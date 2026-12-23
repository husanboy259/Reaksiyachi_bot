"""Application entry point: Telegram bot with no web dashboard."""

from __future__ import annotations

import asyncio
import hashlib
import os

import httpx
import uvicorn
from fastapi import FastAPI

from app.bot import run_bot
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.database.session import dispose_engine, init_db, polling_lock

logger = get_logger(__name__)

app = FastAPI(
    title="Reaksiyachi Bot",
    version="2.0.0",
    description="Reaction management bot powered by the official Telegram Bot API.",
)


@app.get("/healthz", tags=["system"])
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


def _health_port() -> int | None:
    value = os.getenv("PORT")
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


async def _serve_healthz(port: int) -> None:
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=port,
        log_level="warning",
        access_log=False,
    )
    await uvicorn.Server(config).serve()


def _keep_alive_url() -> str | None:
    url = os.getenv("KEEP_ALIVE_URL") or os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        return None
    return url.rstrip("/") + "/healthz"


def _keep_alive_interval() -> float:
    value = os.getenv("KEEP_ALIVE_INTERVAL", "120")
    try:
        return max(30.0, float(value))
    except ValueError:
        return 120.0


def _polling_lock_key() -> int:
    tokens = settings.bot_token_list
    if not tokens:
        return 0
    digest = hashlib.sha256(tokens[0].encode()).digest()
    return int.from_bytes(digest[:8], "big") & ((1 << 63) - 1)


async def _keep_awake(url: str, interval: float) -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        while True:
            try:
                response = await client.get(url)
                logger.debug("Keep-alive ping %s -> %s", url, response.status_code)
            except httpx.HTTPError as exc:
                logger.warning("Keep-alive ping to %s failed: %s", url, exc)
            await asyncio.sleep(interval)


async def _run() -> None:
    configure_logging()
    tasks: list[asyncio.Task[None]] = []
    port = _health_port()
    if port is not None:
        tasks.append(asyncio.create_task(_serve_healthz(port), name="healthz"))
        logger.info("Health server listening on port %s", port)
    keep_url = _keep_alive_url()
    if keep_url is not None:
        tasks.append(
            asyncio.create_task(
                _keep_awake(keep_url, _keep_alive_interval()), name="keep-alive"
            )
        )
        logger.info("Keep-alive ping enabled for %s every %ss", keep_url, _keep_alive_interval())
    elif port is not None:
        logger.warning(
            "Set RENDER_EXTERNAL_URL or KEEP_ALIVE_URL to stop Render free Web Service from sleeping"
        )
    try:
        await init_db()
        async with polling_lock(_polling_lock_key()):
            logger.info("Starting Telegram bot")
            await run_bot()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await dispose_engine()
        logger.info("Application stopped")


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
