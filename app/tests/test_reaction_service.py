import pytest
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.methods import SetMessageReaction
from aiogram.types import ReactionTypeCustomEmoji, ReactionTypeEmoji

from app.core.config import Settings
from app.services.reaction_service import ReactionService
from app.tests.conftest import FakeBot


async def test_send_reaction_calls_bot() -> None:
    bot = FakeBot()
    service = ReactionService(bot)

    result = await service.send_reaction(-100, 5, "🔥")

    assert result.success is True
    assert bot.sent == [(-100, 5, "🔥")]


async def test_send_reaction_uses_all_bots() -> None:
    first = FakeBot()
    second = FakeBot()
    service = ReactionService([first, second])

    result = await service.send_reaction(-100, 5, "🔥")

    assert result.success is True
    assert result.successes == 2
    assert result.total == 2
    assert first.sent == [(-100, 5, "🔥")]
    assert second.sent == [(-100, 5, "🔥")]


async def test_send_reaction_rotates_emojis_across_bots() -> None:
    emojis = ["🔥", "👍", "❤", "🎉", "👏"]
    bots = [FakeBot() for _ in range(10)]
    service = ReactionService(bots)

    result = await service.send_reaction(-100, 5, emojis)

    assert result.success is True
    assert [bot.sent[0][2] for bot in bots] == emojis * 2


async def test_send_reaction_retries_invalid_emoji_with_next_choice() -> None:
    class InvalidOnceBot(FakeBot):
        async def set_message_reaction(self, chat_id, message_id, reaction) -> None:
            if reaction[0].emoji == "🔥":
                raise TelegramBadRequest(
                    SetMessageReaction(chat_id=chat_id, message_id=message_id, reaction=[]),
                    "Bad Request: REACTION_INVALID",
                )
            await super().set_message_reaction(chat_id, message_id, reaction)

    bot = InvalidOnceBot()
    service = ReactionService(bot)

    result = await service.send_reaction(-100, 5, ["🔥", "👍"])

    assert result.success is True
    assert bot.sent == [(-100, 5, "👍")]


async def test_send_reaction_falls_back_to_chat_custom_emoji() -> None:
    custom = ReactionTypeCustomEmoji(custom_emoji_id="5368324170671202286")

    class RestrictedBot(FakeBot):
        async def get_chat(self, identifier):
            chat = await super().get_chat(identifier)
            chat.available_reactions = [custom]
            return chat

        async def set_message_reaction(self, chat_id, message_id, reaction) -> None:
            if isinstance(reaction[0], ReactionTypeEmoji):
                raise TelegramBadRequest(
                    SetMessageReaction(chat_id=chat_id, message_id=message_id, reaction=[]),
                    "Bad Request: REACTION_INVALID",
                )
            self.sent.append((chat_id, message_id, reaction[0].custom_emoji_id))

    bot = RestrictedBot()
    service = ReactionService(bot)

    result = await service.send_reaction(-100, 5, ["🔥", "👍"])

    assert result.success is True
    assert bot.sent == [(-100, 5, "5368324170671202286")]


async def test_send_reaction_explains_restricted_reactions() -> None:
    class RestrictedBot(FakeBot):
        async def set_message_reaction(self, chat_id, message_id, reaction) -> None:
            raise TelegramBadRequest(
                SetMessageReaction(chat_id=chat_id, message_id=message_id, reaction=[]),
                "Bad Request: REACTION_INVALID",
            )

    bot = RestrictedBot()
    service = ReactionService(bot)

    result = await service.send_reaction(-100, 5, "🔥")

    assert result.success is False
    assert "restricted" in (result.error or "").lower()


async def test_send_reaction_reports_partial_failure() -> None:
    failed = FakeBot(
        fail=TelegramAPIError(
            SetMessageReaction(chat_id=-100, message_id=5, reaction=[]), "boom"
        )
    )
    working = FakeBot()
    service = ReactionService([failed, working])

    result = await service.send_reaction(-100, 5, "🔥")

    assert result.success is True
    assert result.successes == 1
    assert result.total == 2
    assert "boom" in (result.error or "")
    assert working.sent == [(-100, 5, "🔥")]


async def test_send_reaction_rejects_invalid_emoji() -> None:
    bot = FakeBot()
    service = ReactionService(bot)

    result = await service.send_reaction(-100, 5, "🚀")

    assert result.success is False
    assert "unsupported" in (result.error or "")
    assert bot.sent == []


async def test_permission_check_admin_channel() -> None:
    service = ReactionService(FakeBot(kind="channel", status="administrator"))

    ok, reason = await service.check_permissions(-100, "channel")

    assert ok is True
    assert reason == ""


async def test_permission_check_non_admin_channel() -> None:
    service = ReactionService(FakeBot(kind="channel", status="member"))

    ok, reason = await service.check_permissions(-100, "channel")

    assert ok is False
    assert "administrator" in reason


async def test_permission_check_group_member() -> None:
    service = ReactionService(FakeBot(kind="supergroup", status="member"))

    ok, _ = await service.check_permissions(-100, "supergroup")

    assert ok is True


def test_bot_token_list_parses_multiple_tokens() -> None:
    settings = Settings(
        bot_token="",
        bot_tokens="111:a; 222:b\n333:c, 111:a, invalid",
    )

    assert settings.bot_token_list == ["111:a", "222:b", "333:c"]
    assert settings.bot_configured is True


def test_bot_token_list_falls_back_to_single_token() -> None:
    settings = Settings(bot_token="111:a", bot_tokens="")

    assert settings.bot_token_list == ["111:a"]


def test_render_postgres_url_is_normalized_to_asyncpg() -> None:
    settings = Settings(database_url="postgres://user:pass@host:5432/db")

    assert settings.database_url == "postgresql+asyncpg://user:pass@host:5432/db"


def test_database_target_hides_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.config import settings
    from app.database.session import _database_target

    monkeypatch.setattr(
        settings,
        "database_url",
        "postgresql+asyncpg://user:secret@example.render.com:5432/reactions",
    )

    assert _database_target() == "example.render.com:5432/reactions"
