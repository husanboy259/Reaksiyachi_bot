"""Key/value settings repository."""

from __future__ import annotations

from sqlalchemy import select

from app.database.models import BotSetting
from app.database.repositories.base import BaseRepository


class SettingsRepository(BaseRepository[BotSetting]):
    model = BotSetting

    async def get(self, key: str, default: str | None = None) -> str | None:
        setting = await self.session.get(BotSetting, key)
        return setting.value if setting else default

    async def set(self, key: str, value: str) -> BotSetting:
        setting = await self.session.get(BotSetting, key)
        if setting is None:
            setting = BotSetting(key=key, value=value)
            self.session.add(setting)
        else:
            setting.value = value
        await self.session.flush()
        return setting

    async def all_dict(self) -> dict[str, str]:
        result = await self.session.execute(select(BotSetting))
        return {row.key: row.value for row in result.scalars().all()}
