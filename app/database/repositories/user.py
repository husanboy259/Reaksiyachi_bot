"""User persistence helpers."""

from __future__ import annotations

from sqlalchemy import func, select

from app.core.config import settings
from app.database.models import User
from app.database.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_id(self, telegram_id: int) -> User | None:
        return await self.session.get(User, telegram_id)

    async def get_or_create(
        self,
        telegram_id: int,
        *,
        username: str | None = None,
        full_name: str | None = None,
    ) -> User:
        user = await self.session.get(User, telegram_id)
        is_admin = telegram_id in settings.admin_id_list
        if user is None:
            user = User(
                id=telegram_id,
                username=username,
                full_name=full_name,
                is_admin=is_admin,
                language=settings.default_language,
            )
            self.session.add(user)
        else:
            user.username = username or user.username
            user.full_name = full_name or user.full_name
            if is_admin and not user.is_admin:
                user.is_admin = True
        await self.session.flush()
        return user

    async def is_admin(self, telegram_id: int) -> bool:
        user = await self.session.get(User, telegram_id)
        return bool(user and user.is_active and user.is_admin)

    async def set_language(self, telegram_id: int, language: str) -> None:
        user = await self.session.get(User, telegram_id)
        if user:
            user.language = language
            await self.session.flush()

    async def set_active(self, telegram_id: int, active: bool) -> None:
        user = await self.session.get(User, telegram_id)
        if user:
            user.is_active = active
            await self.session.flush()

    async def set_admin(self, telegram_id: int, is_admin: bool) -> None:
        user = await self.session.get(User, telegram_id)
        if user:
            user.is_admin = is_admin
            await self.session.flush()

    async def list_paginated(self, offset: int = 0, limit: int = 50) -> list[User]:
        result = await self.session.execute(
            select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all())

    async def count(self) -> int:
        result = await self.session.execute(select(func.count()).select_from(User))
        return int(result.scalar_one())
