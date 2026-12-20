"""Audit log repository."""

from __future__ import annotations

from sqlalchemy import select

from app.database.models import AuditLog
from app.database.repositories.base import BaseRepository


class AuditRepository(BaseRepository[AuditLog]):
    model = AuditLog

    async def record(
        self, *, user_id: int | None, action: str, details: str = ""
    ) -> AuditLog:
        log = AuditLog(user_id=user_id, action=action, details=details)
        self.session.add(log)
        await self.session.flush()
        return log

    async def recent(self, limit: int = 50) -> list[AuditLog]:
        result = await self.session.execute(
            select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())
