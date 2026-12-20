"""Reaction audit log persistence."""

from __future__ import annotations

from sqlalchemy import func, select

from app.database.models import Chat, ReactionLog
from app.database.repositories.base import BaseRepository


class ReactionLogRepository(BaseRepository[ReactionLog]):
    model = ReactionLog

    async def create(
        self,
        *,
        telegram_chat_id: int,
        message_id: int,
        emoji: str,
        status: str = "pending",
        source: str = "auto",
        chat_id: int | None = None,
        error: str | None = None,
        approved_by: int | None = None,
    ) -> ReactionLog:
        log = ReactionLog(
            chat_id=chat_id,
            telegram_chat_id=telegram_chat_id,
            message_id=message_id,
            emoji=emoji,
            status=status,
            source=source,
            error=error,
            approved_by=approved_by,
        )
        self.session.add(log)
        await self.session.flush()
        return log

    async def recent(self, limit: int = 50) -> list[ReactionLog]:
        result = await self.session.execute(
            select(ReactionLog)
            .order_by(ReactionLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def recent_for_owner(
        self, owner_id: int, limit: int = 50
    ) -> list[ReactionLog]:
        result = await self.session.execute(
            select(ReactionLog)
            .join(Chat, ReactionLog.chat_id == Chat.id)
            .where(Chat.owner_id == owner_id)
            .order_by(ReactionLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def recent_for_chat(self, chat_id: int, limit: int = 20) -> list[ReactionLog]:
        result = await self.session.execute(
            select(ReactionLog)
            .where(ReactionLog.chat_id == chat_id)
            .order_by(ReactionLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def already_reacted(self, telegram_chat_id: int, message_id: int) -> bool:
        result = await self.session.execute(
            select(func.count())
            .select_from(ReactionLog)
            .where(
                ReactionLog.telegram_chat_id == telegram_chat_id,
                ReactionLog.message_id == message_id,
                ReactionLog.status == "success",
            )
        )
        return int(result.scalar_one()) > 0

    async def set_status(
        self, log_id: int, status: str, *, error: str | None = None
    ) -> None:
        log = await self.session.get(ReactionLog, log_id)
        if log:
            log.status = status
            log.error = error
            await self.session.flush()

    async def count_by_status(self) -> dict[str, int]:
        result = await self.session.execute(
            select(ReactionLog.status, func.count()).group_by(ReactionLog.status)
        )
        return {row[0]: int(row[1]) for row in result.all()}

    async def count(self) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(ReactionLog)
        )
        return int(result.scalar_one())
