from app.database.repositories import ChatBotRepository, ChatRepository
from app.services.monitoring_service import MonitoringService
from app.tests.conftest import FakeBot


async def test_register_chat_seeds_reactions(session) -> None:
    bot = FakeBot()
    service = MonitoringService(session, bot)

    chat = await service.register_chat(-1001234567890, owner_id=111)

    assert chat.telegram_id == -1001234567890
    assert chat.kind == "channel"
    stored = await ChatRepository(session).get_by_telegram_id(chat.telegram_id)
    assert stored is not None


async def test_register_chat_uses_configured_default_mode(session, monkeypatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "default_reaction_mode", "auto")
    service = MonitoringService(session, FakeBot())

    chat = await service.register_chat(-1001234567890, owner_id=111)

    assert chat.reaction_mode == "auto"


async def test_invalid_default_mode_falls_back_to_manual(session, monkeypatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "default_reaction_mode", "fast")
    service = MonitoringService(session, FakeBot())

    chat = await service.register_chat(-1001234567890, owner_id=111)

    assert chat.reaction_mode == "manual"


async def test_auto_mode_reacts_and_logs(session) -> None:
    bot = FakeBot()
    service = MonitoringService(session, bot)
    chat = await service.register_chat(-1001234567890, owner_id=111)
    chat.reaction_mode = "auto"
    await session.commit()

    result = await service.process_post(chat.telegram_id, 77)

    assert result.status == "success"
    assert result.log is not None
    assert bot.sent
    assert bot.sent[0][1] == 77


async def test_auto_mode_reacts_with_every_bot(session) -> None:
    bots = [FakeBot(), FakeBot()]
    service = MonitoringService(session, bots)
    chat = await service.register_chat(-1001234567890, owner_id=111)
    chat.reaction_mode = "auto"
    await session.commit()

    result = await service.process_post(chat.telegram_id, 78)

    assert result.status == "success"
    assert all(bot.sent and bot.sent[0][1] == 78 for bot in bots)


async def test_auto_mode_rotates_five_reaction_types(session, monkeypatch) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "reaction_variants", 5)
    bots = [FakeBot(chat_id=-1001234567891) for _ in range(10)]
    service = MonitoringService(session, bots)
    chat = await service.register_chat(-1001234567891, owner_id=111)
    chat.reaction_mode = "auto"
    await session.commit()

    result = await service.process_post(chat.telegram_id, 79)

    assert result.status == "success"
    sent = [bot.sent[0] for bot in bots]
    assert all(item[1] == 79 for item in sent)
    assert len({item[2] for item in sent}) == 5
    assert len((result.emoji or "").split()) == 5


async def test_auto_mode_uses_only_selected_bots(session) -> None:
    bots = [FakeBot(), FakeBot()]
    service = MonitoringService(session, bots)
    chat = await service.register_chat(-1001234567890, owner_id=111)
    await ChatBotRepository(session).add(chat.id, 1)
    chat.reaction_mode = "auto"
    await session.commit()

    result = await service.process_post(chat.telegram_id, 77)

    assert result.status == "success"
    assert bots[0].sent == []
    assert bots[1].sent and bots[1].sent[0][1] == 77


async def test_duplicate_post_is_skipped(session) -> None:
    bot = FakeBot()
    service = MonitoringService(session, bot)
    chat = await service.register_chat(-1001234567890, owner_id=111)
    chat.reaction_mode = "auto"
    await session.commit()

    first = await service.process_post(chat.telegram_id, 88)
    second = await service.process_post(chat.telegram_id, 88)

    assert first.status == "success"
    assert second.status == "skipped"


async def test_manual_mode_requires_approval(session) -> None:
    bot = FakeBot()
    service = MonitoringService(session, bot)
    chat = await service.register_chat(-1001234567890, owner_id=111)

    result = await service.process_post(chat.telegram_id, 99)

    assert result.status == "pending"
    assert result.needs_approval is True
    assert result.log is not None
    assert bot.sent == []

    approved = await service.approve(result.log.id, approved_by=111)

    assert approved is not None
    assert approved.status == "success"
    assert bot.sent and bot.sent[0][1] == 99


async def test_concurrent_success_is_skipped(session, monkeypatch) -> None:
    service = MonitoringService(session, FakeBot())
    chat = await service.register_chat(-1001234567890, owner_id=111)
    chat.reaction_mode = "auto"
    await session.commit()
    await service.logs.create(
        telegram_chat_id=chat.telegram_id,
        message_id=55,
        emoji="🔥",
        status="success",
    )
    await session.commit()

    async def _always_false(*args, **kwargs) -> bool:
        return False

    monkeypatch.setattr(service.logs, "already_reacted", _always_false)

    result = await service.process_post(chat.telegram_id, 55)

    assert result.status == "skipped"


async def test_unregistered_chat_is_skipped(session) -> None:
    service = MonitoringService(session, FakeBot())

    result = await service.process_post(-999999, 1)

    assert result.status == "skipped"
