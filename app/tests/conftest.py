"""Shared pytest fixtures and a lightweight Telegram Bot test double."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database.models import Base


@pytest_asyncio.fixture
async def engine():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session(engine):
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session


class FakeBot:
    """Minimal async stand-in for aiogram.Bot used by service tests."""

    def __init__(
        self,
        chat_id: int = -1001234567890,
        kind: str = "channel",
        title: str = "Test Channel",
        username: str | None = "testchannel",
        status: str = "administrator",
        can_post: bool = True,
        fail: Exception | None = None,
    ) -> None:
        self.id = 424242
        self.chat_id = chat_id
        self.kind = kind
        self.title = title
        self.username = username
        self.status = status
        self.can_post = can_post
        self.fail = fail
        self.sent: list[tuple[int, int, str]] = []
        self.sent_messages: list[tuple[int, str, dict[str, Any]]] = []

    async def get_me(self) -> SimpleNamespace:
        return SimpleNamespace(id=self.id, username=self.username)

    async def get_chat(self, identifier: Any) -> SimpleNamespace:
        return SimpleNamespace(
            id=self.chat_id,
            type=self.kind,
            title=self.title,
            username=self.username,
        )

    async def get_chat_member(self, chat_id: int, user_id: int) -> SimpleNamespace:
        return SimpleNamespace(status=self.status, can_post_messages=self.can_post)

    async def set_message_reaction(
        self, chat_id: int, message_id: int, reaction: list[Any]
    ) -> None:
        if self.fail is not None:
            raise self.fail
        emoji = reaction[0].emoji
        self.sent.append((chat_id, message_id, emoji))

    async def send_message(self, *args: Any, **kwargs: Any) -> None:
        if len(args) >= 2:
            self.sent_messages.append((args[0], args[1], kwargs))
        return None
