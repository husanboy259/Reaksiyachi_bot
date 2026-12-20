"""Chat (channel/group) persistence helpers."""

from __future__ import annotations

from sqlalchemy import func, select

from app.database.models import Chat
from app.database.repositories.base import BaseRepository


class ChatRepository(BaseRepository[Chat]):
    model = Chat

    async def get_by_telegram_id(self, telegram_id: int) -> Chat | None:
        result = await self.session.execute(
            select(Chat).where(Chat.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Chat | None:
        clean = username.lstrip("@").lower()
        result = await self.session.execute(
            select(Chat).where(func.lower(Chat.username) == clean)
        )
        return result.scalar_one_or_none()

    async def register(
        self,
        *,
        telegram_id: int,
        title: str,
        kind: str,
        username: str | None = None,
        owner_id: int | None = None,
        reaction_mode: str = "manual",
    ) -> Chat:
        chat = await self.get_by_telegram_id(telegram_id)
        if chat is None:
            chat = Chat(
                telegram_id=telegram_id,
                title=title,
                kind=kind,
                username=username,
                owner_id=owner_id,
                reaction_mode=reaction_mode,
            )
            self.session.add(chat)
        else:
            chat.title = title
            chat.kind = kind
            chat.username = username or chat.username
            chat.is_active = True
            if owner_id:
                chat.owner_id = owner_id
        await self.session.flush()
        return chat

    async def list_all(
        self, *, kind: str | None = None, active_only: bool = False
    ) -> list[Chat]:
        stmt = select(Chat).order_by(Chat.created_at.desc())
        if kind == "channel":
            stmt = stmt.where(Chat.kind == "channel")
        elif kind == "group":
            stmt = stmt.where(Chat.kind.in_(("group", "supergroup")))
        if active_only:
            stmt = stmt.where(Chat.is_active.is_(True))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_for_owner(
        self, owner_id: int, *, kind: str | None = None, active_only: bool = False
    ) -> list[Chat]:
        stmt = (
            select(Chat)
            .where(Chat.owner_id == owner_id)
            .order_by(Chat.created_at.desc())
        )
        if kind == "channel":
            stmt = stmt.where(Chat.kind == "channel")
        elif kind == "group":
            stmt = stmt.where(Chat.kind.in_(("group", "supergroup")))
        if active_only:
            stmt = stmt.where(Chat.is_active.is_(True))
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def monitored(self) -> list[Chat]:
        result = await self.session.execute(
            select(Chat).where(
                Chat.is_active.is_(True), Chat.monitoring_enabled.is_(True)
            )
        )
        return list(result.scalars().all())

    async def set_monitoring(self, chat_id: int, enabled: bool) -> None:
        chat = await self.session.get(Chat, chat_id)
        if chat:
            chat.monitoring_enabled = enabled
            await self.session.flush()

    async def set_reaction_mode(self, chat_id: int, mode: str) -> None:
        chat = await self.session.get(Chat, chat_id)
        if chat:
            chat.reaction_mode = mode
            await self.session.flush()

    async def set_active(self, chat_id: int, active: bool) -> None:
        chat = await self.session.get(Chat, chat_id)
        if chat:
            chat.is_active = active
            await self.session.flush()

    async def count_by_kind(self) -> dict[str, int]:
        result = await self.session.execute(
            select(Chat.kind, func.count()).group_by(Chat.kind)
        )
        return {row[0]: int(row[1]) for row in result.all()}

    async def count(self, *, active_only: bool = False) -> int:
        stmt = select(func.count()).select_from(Chat)
        if active_only:
            stmt = stmt.where(Chat.is_active.is_(True))
        result = await self.session.execute(stmt)
        return int(result.scalar_one())
