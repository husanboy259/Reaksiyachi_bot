"""Aggregated statistics for the bot and the dashboard."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ReactionStatus
from app.database.repositories import (
    AuditRepository,
    ChatRepository,
    ReactionLogRepository,
    UserRepository,
)


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.chats = ChatRepository(session)
        self.logs = ReactionLogRepository(session)
        self.audit = AuditRepository(session)

    async def overview(self, recent_limit: int = 10) -> dict:
        chat_counts = await self.chats.count_by_kind()
        status_counts = await self.logs.count_by_status()
        total_reactions = await self.logs.count()
        success = status_counts.get(ReactionStatus.SUCCESS, 0)
        failed = status_counts.get(ReactionStatus.FAILED, 0)

        attempted = success + failed
        success_rate = round(success / attempted * 100, 1) if attempted else 0.0

        return {
            "users": await self.users.count(),
            "channels": chat_counts.get("channel", 0),
            "groups": chat_counts.get("group", 0) + chat_counts.get("supergroup", 0),
            "total_chats": sum(chat_counts.values()),
            "reactions_total": total_reactions,
            "reactions_success": success,
            "reactions_failed": failed,
            "reactions_pending": status_counts.get(ReactionStatus.PENDING, 0),
            "reactions_skipped": status_counts.get(ReactionStatus.SKIPPED, 0),
            "success_rate": success_rate,
            "recent_logs": await self.logs.recent(recent_limit),
            "recent_audit": await self.audit.recent(recent_limit),
        }

    async def bot_summary(self) -> str:
        data = await self.overview(recent_limit=0)
        return (
            "Chats: {total_chats} | Reactions: {reactions_total} | "
            "Success: {reactions_success} | Failed: {reactions_failed} | "
            "Pending: {reactions_pending}"
        ).format(**data)
