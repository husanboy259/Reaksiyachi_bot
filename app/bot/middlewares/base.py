"""Shared aiogram middlewares: per-update DB session and rate limiting."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.logging import get_logger
from app.database.repositories import UserRepository

logger = get_logger(__name__)


class DbSessionMiddleware(BaseMiddleware):
    """Open a session per update, upsert the acting user and expose both."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self.session_factory = session_factory

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        async with self.session_factory() as session:
            data["session"] = session

            tg_user = data.get("event_from_user")
            if tg_user is not None:
                repo = UserRepository(session)
                try:
                    db_user = await repo.get_or_create(
                        tg_user.id,
                        username=tg_user.username,
                        full_name=tg_user.full_name,
                    )
                    await session.commit()
                    data["db_user"] = db_user
                except Exception:  # pragma: no cover - defensive
                    await session.rollback()
                    logger.exception("Failed to upsert user %s", tg_user.id)

            return await handler(event, data)


class RateLimitMiddleware(BaseMiddleware):
    """Simple in-memory throttle, one bucket per Telegram user.

    The in-memory fallback is intentional: Redis is optional, and losing the
    bucket on restart is acceptable for protecting against accidental floods.
    """

    def __init__(self, min_interval: float = 0.5) -> None:
        self.min_interval = min_interval
        self._last_seen: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None or not isinstance(event, Update):
            return await handler(event, data)

        now = time.monotonic()
        previous = self._last_seen.get(user.id, 0.0)
        if now - previous < self.min_interval:
            return None
        self._last_seen[user.id] = now

        if len(self._last_seen) > 10_000:  # pragma: no cover - housekeeping
            cutoff = now - 300
            self._last_seen = {
                uid: ts for uid, ts in self._last_seen.items() if ts > cutoff
            }

        return await handler(event, data)
