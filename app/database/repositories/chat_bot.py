"""Repository for bots assigned to chats."""

from __future__ import annotations

from sqlalchemy import select

from app.database.models import ChatBot
from app.database.repositories.base import BaseRepository


class ChatBotRepository(BaseRepository[ChatBot]):
    model = ChatBot

    async def list_for_chat(self, chat_id: int) -> list[ChatBot]:
        result = await self.session.execute(
            select(ChatBot)
            .where(ChatBot.chat_id == chat_id)
            .order_by(ChatBot.bot_index)
        )
        return list(result.scalars().all())

    async def bot_indices(self, chat_id: int) -> list[int]:
        links = await self.list_for_chat(chat_id)
        return [link.bot_index for link in links]

    async def add(
        self,
        chat_id: int,
        bot_index: int,
        *,
        telegram_id: int | None = None,
        username: str | None = None,
    ) -> ChatBot:
        result = await self.session.execute(
            select(ChatBot).where(
                ChatBot.chat_id == chat_id, ChatBot.bot_index == bot_index
            )
        )
        link = result.scalar_one_or_none()
        if link is None:
            link = ChatBot(
                chat_id=chat_id,
                bot_index=bot_index,
                telegram_id=telegram_id,
                username=username,
            )
            self.session.add(link)
        else:
            link.telegram_id = telegram_id
            link.username = username
        await self.session.flush()
        return link
