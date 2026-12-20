import pytest
from sqlalchemy.exc import IntegrityError

from app.database.repositories import (
    ChatRepository,
    ReactionLogRepository,
    ReactionRepository,
    UserRepository,
)
from app.services.analytics_service import AnalyticsService


async def test_user_get_or_create_updates_fields(session) -> None:
    repo = UserRepository(session)
    await repo.get_or_create(111, username="old", full_name="Old Name")
    await session.commit()

    again = await repo.get_or_create(111, username="new", full_name=None)
    await session.commit()

    assert again.id == 111
    assert again.username == "new"
    assert again.full_name == "Old Name"
    assert await repo.count() == 1


async def test_user_language_and_admin_flags(session) -> None:
    repo = UserRepository(session)
    await repo.get_or_create(222, username="u")
    await repo.set_language(222, "ru")
    await repo.set_admin(222, True)
    await session.commit()

    user = await repo.get_by_id(222)
    assert user is not None
    assert user.language == "ru"
    assert await repo.is_admin(222) is True


async def test_chat_registration_is_idempotent(session) -> None:
    repo = ChatRepository(session)
    first = await repo.register(
        telegram_id=-1001, title="A", kind="channel", username="a"
    )
    await session.commit()
    second = await repo.register(
        telegram_id=-1001, title="A renamed", kind="channel"
    )
    await session.commit()

    assert first.id == second.id
    assert second.title == "A renamed"
    assert await repo.count() == 1


async def test_reaction_pick_uses_configuration(session) -> None:
    chat_repo = ChatRepository(session)
    chat = await chat_repo.register(telegram_id=-1002, title="B", kind="channel")
    await session.commit()

    reaction_repo = ReactionRepository(session)
    await reaction_repo.replace_for_chat(chat.id, ["🔥", "👍"])
    await session.commit()

    picks = {await reaction_repo.pick(chat.id) for _ in range(20)}
    assert picks.issubset({"🔥", "👍"})
    assert picks


async def test_reaction_log_duplicate_detection(session) -> None:
    logs = ReactionLogRepository(session)
    await logs.create(
        telegram_chat_id=-1003,
        message_id=10,
        emoji="🔥",
        status="success",
    )
    await session.commit()

    assert await logs.already_reacted(-1003, 10) is True
    assert await logs.already_reacted(-1003, 11) is False


async def test_only_one_success_per_message_allowed(session) -> None:
    logs = ReactionLogRepository(session)
    await logs.create(
        telegram_chat_id=-1003, message_id=12, emoji="🔥", status="success"
    )
    await session.commit()

    with pytest.raises(IntegrityError):
        await logs.create(
            telegram_chat_id=-1003, message_id=12, emoji="👍", status="success"
        )
        await session.commit()
    await session.rollback()


async def test_failed_logs_are_not_unique(session) -> None:
    logs = ReactionLogRepository(session)
    for emoji in ("🔥", "👍"):
        await logs.create(
            telegram_chat_id=-1003, message_id=13, emoji=emoji, status="failed"
        )
    await session.commit()

    assert await logs.count() == 2


async def test_analytics_overview_counts(session) -> None:
    chat_repo = ChatRepository(session)
    chat = await chat_repo.register(
        telegram_id=-1004, title="C", kind="channel"
    )
    await session.commit()

    logs = ReactionLogRepository(session)
    await logs.create(
        telegram_chat_id=-1004, message_id=1, emoji="🔥", status="success", chat_id=chat.id
    )
    await logs.create(
        telegram_chat_id=-1004, message_id=2, emoji="🔥", status="failed", chat_id=chat.id
    )
    await session.commit()

    data = await AnalyticsService(session).overview(recent_limit=5)
    assert data["channels"] == 1
    assert data["reactions_total"] == 2
    assert data["reactions_success"] == 1
    assert data["reactions_failed"] == 1
    assert data["success_rate"] == 50.0
