"""Application entry point: Telegram bot with no web dashboard."""

from __future__ import annotations

import asyncio
import os

import uvicorn
from fastapi import FastAPI

from app.bot import run_bot
from app.core.logging import configure_logging, get_logger
from app.database.session import dispose_engine, init_db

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


async def _run() -> None:
    configure_logging()
    health_task: asyncio.Task[None] | None = None
    port = _health_port()
    if port is not None:
        health_task = asyncio.create_task(_serve_healthz(port))
        logger.info("Health server listening on port %s", port)
    try:
        await init_db()
        logger.info("Starting Telegram bot")
        await run_bot()
    finally:
        if health_task is not None:
            health_task.cancel()
            await asyncio.gather(health_task, return_exceptions=True)
        await dispose_engine()
        logger.info("Application stopped")


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
