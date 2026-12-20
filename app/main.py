"""Application entry point: Telegram bot with no web dashboard."""

from __future__ import annotations

import asyncio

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


async def _run() -> None:
    configure_logging()
    await init_db()
    logger.info("Starting Telegram bot")
    try:
        await run_bot()
    finally:
        await dispose_engine()
        logger.info("Application stopped")


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
