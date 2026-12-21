from types import SimpleNamespace

from app.bot.handlers.admin import (
    delete_config,
    handle_approval,
    list_logs,
    manage_chat,
    manage_user,
    resolve_log_command,
    save_config,
    start_register,
)
from app.bot.handlers.channel import _notify_approval
from app.bot.handlers.common import (
    handle_admin_command,
    handle_bot_selection,
    handle_history,
    handle_menu,
    handle_shared_chat,
    handle_start,
    handle_stats,
)
from app.bot.keyboards.main import main_menu
from app.core.i18n import t
from app.database.repositories import (
    ChatBotRepository,
    ChatRepository,
    ReactionLogRepository,
    SettingsRepository,
    UserRepository,
)
from app.services.monitoring_service import PostResult
from app.tests.conftest import FakeBot


class FakeMessage:
    def __init__(
        self,
        text: str,
        user_id: int = 1001,
        chat_shared: object | None = None,
    ) -> None:
        self.text = text
        self.from_user = SimpleNamespace(id=user_id)
        self.chat_shared = chat_shared
        self.answers: list[str] = []
        self.reply_markups: list[object] = []

    async def answer(self, text: str, **kwargs: object) -> None:
        self.answers.append(text)
        if "reply_markup" in kwargs:
            self.reply_markups.append(kwargs["reply_markup"])

    async def edit_reply_markup(self, **kwargs: object) -> None:
        return None


class FakeCallback:
    def __init__(self, data: str, message: FakeMessage, user_id: int = 1001) -> None:
        self.data = data
        self.message = message
        self.from_user = SimpleNamespace(id=user_id)
        self.answers: list[tuple[str, bool]] = []

    async def answer(self, text: str = "", show_alert: bool = False) -> None:
        self.answers.append((text, show_alert))


class FakeState:
    def __init__(self) -> None:
        self.value: object | None = None
        self.data: dict[str, object] = {}

    async def set_state(self, value: object) -> None:
        self.value = value

    async def update_data(self, **kwargs: object) -> None:
        self.data.update(kwargs)

    async def get_data(self) -> dict[str, object]:
        return dict(self.data)

    async def clear(self) -> None:
        self.value = None
        self.data = {}


def _db_user(user_id: int, *, admin: bool = True):
    return SimpleNamespace(
        id=user_id, is_active=True, is_admin=admin, language="uz"
    )


def test_main_menu_hides_admin_actions_for_regular_users() -> None:
    markup = main_menu("uz", is_admin=False)
    texts = [button.text for row in markup.keyboard for button in row]

    assert t("btn_reactions", "uz") in texts
    assert t("btn_history", "uz") in texts
    assert t("btn_dashboard", "uz") not in texts
    assert t("btn_stats", "uz") not in texts
    assert t("btn_admin", "uz") not in texts


async def test_stats_handler_is_admin_only(session) -> None:
    message = FakeMessage("/stats")

    await handle_stats(message, session, _db_user(1001, admin=False))

    assert message.answers == [t("admin_only", "uz")]


async def test_dashboard_button_is_admin_only(session) -> None:
    message = FakeMessage(t("btn_dashboard", "uz"))

    await handle_menu(message, session, _db_user(1001, admin=False))

    assert message.answers == [t("admin_only", "uz")]


async def test_reaction_settings_shows_only_own_chats(session) -> None:
    await ChatRepository(session).register(
        telegram_id=-10081, title="Own Channel", kind="channel", owner_id=1001
    )
    await ChatRepository(session).register(
        telegram_id=-10082, title="Other Channel", kind="channel", owner_id=2002
    )
    await session.commit()
    message = FakeMessage(t("btn_reactions", "uz"))

    await handle_menu(message, session, _db_user(1001, admin=False))

    assert "Own Channel" in message.answers[0]
    assert "Other Channel" not in message.answers[0]


async def test_channels_menu_shows_only_own_chats_for_admin(session) -> None:
    await ChatRepository(session).register(
        telegram_id=-10085, title="Admin Own Channel", kind="channel", owner_id=1001
    )
    await ChatRepository(session).register(
        telegram_id=-10086, title="User Channel", kind="channel", owner_id=2002
    )
    await session.commit()
    message = FakeMessage(t("btn_channels", "uz"))

    await handle_menu(message, session, _db_user(1001, admin=True))

    assert "Admin Own Channel" in message.answers[0]
    assert "User Channel" not in message.answers[0]


async def test_history_shows_only_own_chat_logs(session) -> None:
    chats = ChatRepository(session)
    own = await chats.register(
        telegram_id=-10083, title="Own Log Chat", kind="channel", owner_id=1001
    )
    other = await chats.register(
        telegram_id=-10084, title="Other Log Chat", kind="channel", owner_id=2002
    )
    logs = ReactionLogRepository(session)
    await logs.create(
        chat_id=own.id,
        telegram_chat_id=own.telegram_id,
        message_id=111,
        emoji="🔥",
        status="success",
    )
    await logs.create(
        chat_id=other.id,
        telegram_chat_id=other.telegram_id,
        message_id=222,
        emoji="👍",
        status="success",
    )
    await session.commit()
    message = FakeMessage("/history")

    await handle_history(message, session, _db_user(1001, admin=False))

    assert "#111" in message.answers[0]
    assert "#222" not in message.answers[0]


async def test_approval_notification_goes_only_to_chat_owner(session) -> None:
    chat = await ChatRepository(session).register(
        telegram_id=-10085, title="Owner Only Chat", kind="channel", owner_id=1001
    )
    log = await ReactionLogRepository(session).create(
        chat_id=chat.id,
        telegram_chat_id=chat.telegram_id,
        message_id=123,
        emoji="🔥",
        status="pending",
    )
    await session.commit()
    bot = FakeBot()

    await _notify_approval(
        bot,
        PostResult(status="pending", chat=chat, log=log, emoji="🔥"),
        session,
    )

    assert [recipient for recipient, _, _ in bot.sent_messages] == [1001]


async def test_approval_answers_callback_immediately(session) -> None:
    await ChatRepository(session).register(
        telegram_id=-10093, title="Approval Chat", kind="channel"
    )
    log = await ReactionLogRepository(session).create(
        telegram_chat_id=-10093,
        message_id=7,
        emoji="🔥 👍 ❤",
        status="pending",
    )
    await session.commit()
    bots = [FakeBot() for _ in range(3)]
    message = FakeMessage("")
    callback = FakeCallback(f"approve:{log.id}", message)

    await handle_approval(
        callback, session, bots[0], _db_user(1001), reaction_bots=bots
    )

    assert callback.answers == [("", False)]
    assert "3/3" in message.answers[0]


async def test_start_shows_all_configured_bots_as_buttons() -> None:
    bots = [FakeBot(username=f"reaksiyachi_{index}") for index in range(1, 11)]
    message = FakeMessage("/start")

    await handle_start(message, _db_user(1001), reaction_bots=bots)

    markup = message.reply_markups[0]
    buttons = [button for row in markup.inline_keyboard for button in row]
    assert "10 ta" in message.answers[0]
    assert [button.callback_data for button in buttons] == [
        f"bot:{index}" for index in range(10)
    ]
    assert all(
        f"@reaksiyachi_{index}" in button.text
        for index, button in enumerate(buttons, start=1)
    )


async def test_register_shows_instructions_and_username_buttons_only() -> None:
    bots = [FakeBot(username=f"reaksiyachi_{index}") for index in range(1, 4)]
    message = FakeMessage("/register")
    state = FakeState()

    await start_register(message, state, _db_user(1001), reaction_bots=bots)

    text = message.answers[0]
    buttons = [
        button
        for row in message.reply_markups[0].inline_keyboard
        for button in row
    ]
    assert state.value is not None
    assert "kanal/guruh" in text
    assert t("register_add_bots", "uz") in text
    assert not any(f"@reaksiyachi_{index}" in text for index in range(1, 4))
    assert [button.callback_data for button in buttons] == [
        "bot:0",
        "bot:1",
        "bot:2",
    ]
    assert all(
        f"@reaksiyachi_{index}" in button.text
        for index, button in enumerate(buttons, start=1)
    )


async def test_bot_button_requests_telegram_chat_selection() -> None:
    bots = [FakeBot(username="firstbot"), FakeBot(username="secondbot")]
    message = FakeMessage("")
    state = FakeState()
    callback = FakeCallback("bot:1", message)

    await handle_bot_selection(
        callback, state, _db_user(1001, admin=False), reaction_bots=bots
    )

    channel = message.reply_markups[0].keyboard[0][0]
    group = message.reply_markups[0].keyboard[1][0]
    assert message.answers == [t("select_chat_prompt", "uz")]
    assert channel.text == t("btn_select_channel", "uz")
    assert channel.request_chat.chat_is_channel is True
    assert channel.request_chat.chat_is_created is True
    assert group.text == t("btn_select_group", "uz")
    assert group.request_chat.chat_is_channel is False
    assert state.data == {"bot_index": 1}


async def test_shared_chat_adds_selected_bot_for_owner_only(session) -> None:
    other = await ChatRepository(session).register(
        telegram_id=-10102, title="Other Channel", kind="channel", owner_id=2002
    )
    await session.commit()
    bots = [
        FakeBot(username="firstbot", chat_id=-10101, title="Native Channel"),
        FakeBot(username="secondbot", chat_id=-10101, title="Native Channel"),
    ]
    state = FakeState()
    message = FakeMessage(
        "",
        chat_shared=SimpleNamespace(
            request_id=1,
            chat_id=-10101,
            title="Native Channel",
            username="nativechannel",
        ),
    )
    callback = FakeCallback("bot:1", message)
    await handle_bot_selection(
        callback, state, _db_user(1001, admin=False), reaction_bots=bots
    )

    await handle_shared_chat(
        message, state, session, _db_user(1001, admin=False), reaction_bots=bots
    )

    chat = await ChatRepository(session).get_by_telegram_id(-10101)
    assert chat is not None
    assert chat.owner_id == 1001
    assert await ChatBotRepository(session).bot_indices(chat.id) == [1]
    assert "secondbot" in message.answers[-1]
    assert state.value is None

    state = FakeState()
    message = FakeMessage(
        "", chat_shared=SimpleNamespace(request_id=1, chat_id=-10102)
    )
    callback = FakeCallback("bot:1", message)
    await handle_bot_selection(
        callback, state, _db_user(1001, admin=True), reaction_bots=bots
    )
    await handle_shared_chat(
        message, state, session, _db_user(1001, admin=True), reaction_bots=bots
    )

    assert message.answers[-1] == t("not_found", "uz")
    assert await ChatBotRepository(session).bot_indices(other.id) == []


async def test_manage_chat_updates_mode(session) -> None:
    chat = await ChatRepository(session).register(
        telegram_id=-10091, title="Bot Chat", kind="channel"
    )
    await session.commit()
    message = FakeMessage(f"/chat {chat.id} mode auto")

    await manage_chat(message, session, _db_user(1001))

    assert chat.reaction_mode == "auto"
    assert message.answers


async def test_manage_chat_rejects_invalid_mode(session) -> None:
    chat = await ChatRepository(session).register(
        telegram_id=-10092, title="Bot Chat", kind="channel"
    )
    await session.commit()
    message = FakeMessage(f"/chat {chat.id} mode fast")

    await manage_chat(message, session, _db_user(1001))

    assert chat.reaction_mode == "manual"
    assert message.answers == ["❌ Noto‘g‘ri qiymat."]


async def test_manage_user_toggles_admin(session) -> None:
    user = await UserRepository(session).get_or_create(2002, username="u2")
    await session.commit()
    message = FakeMessage("/user 2002 admin on")

    await manage_user(message, session, _db_user(1001))

    assert user.is_admin is True
    assert message.answers


async def test_config_save_and_delete(session) -> None:
    save_message = FakeMessage("/config welcome Hello")
    delete_message = FakeMessage("/configdel welcome")
    repo = SettingsRepository(session)

    await save_config(save_message, session, _db_user(1001))
    assert await repo.get("welcome") == "Hello"

    await delete_config(delete_message, session, _db_user(1001))
    assert await repo.get("welcome") is None


async def test_logs_command_is_admin_only(session) -> None:
    message = FakeMessage("/logs")

    await list_logs(message, session, _db_user(3003, admin=False))

    assert "administrator" in message.answers[0]


async def test_resolve_log_command_approves(session) -> None:
    await ChatRepository(session).register(
        telegram_id=-10093, title="Approval Chat", kind="channel"
    )
    log = await ReactionLogRepository(session).create(
        telegram_chat_id=-10093,
        message_id=7,
        emoji="🔥",
        status="pending",
    )
    await session.commit()
    message = FakeMessage(f"/approve {log.id}")

    await resolve_log_command(message, session, FakeBot(), _db_user(1001))

    assert log.status == "success"
    assert message.answers


async def test_resolve_log_command_reports_all_bots(session) -> None:
    await ChatRepository(session).register(
        telegram_id=-10095, title="Summary Chat", kind="channel"
    )
    log = await ReactionLogRepository(session).create(
        telegram_chat_id=-10095,
        message_id=8,
        emoji="🔥",
        status="pending",
    )
    await session.commit()
    bots = [FakeBot(), FakeBot(), FakeBot()]
    message = FakeMessage(f"/approve {log.id}")

    await resolve_log_command(
        message, session, bots[0], _db_user(1001), reaction_bots=bots
    )

    assert "3/3" in message.answers[0]
    assert all(bot.sent for bot in bots)


async def test_admin_panel_button_opens_admin_commands(session) -> None:
    message = FakeMessage("🛠 Admin panel")

    await handle_menu(message, session, _db_user(1001))

    assert "Admin sozlamalari" in message.answers[0]
    assert message.reply_markups


async def test_admin_commands_button_lists_chats(session) -> None:
    await ChatRepository(session).register(
        telegram_id=-10094, title="Inline Chat", kind="channel"
    )
    await session.commit()
    message = FakeMessage("")
    callback = FakeCallback("admincmd:chats", message)

    await handle_admin_command(callback, session, _db_user(1001))

    assert "Inline Chat" in message.answers[0]
    assert callback.answers == [("", False)]
