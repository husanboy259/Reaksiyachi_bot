"""Telegram bot package: dispatcher factory and entry point."""

from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.bot.handlers import admin, channel, common
from app.bot.middlewares import DbSessionMiddleware, RateLimitMiddleware
from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.database.session import SessionFactory

logger = get_logger(__name__)


def build_bots() -> list[Bot]:
    if not settings.bot_configured:
        raise RuntimeError(
            "BOT_TOKEN/BOT_TOKENS is not configured. Copy .env.example to .env and set it."
        )
    return [
        Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        for token in settings.bot_token_list
    ]


def build_bot() -> Bot:
    return build_bots()[0]


def build_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.update.outer_middleware(RateLimitMiddleware())
    dispatcher.update.outer_middleware(DbSessionMiddleware(SessionFactory))
    dispatcher.include_router(admin.router)
    dispatcher.include_router(channel.router)
    dispatcher.include_router(common.router)
    return dispatcher


async def run_bot() -> None:
    configure_logging()
    bots = build_bots()
    dispatcher = build_dispatcher()
    dispatcher["reaction_bots"] = bots
    primary = bots[0]
    logger.info("Starting Telegram bot polling (%s bot(s), primary=%s)", len(bots), primary.id if getattr(primary, "id", None) else "n/a")
    try:
        await dispatcher.start_polling(
            primary, allowed_updates=dispatcher.resolve_used_update_types()
        )
    finally:
        for bot in bots:
            await bot.session.close()
        logger.info("Bot stopped")
