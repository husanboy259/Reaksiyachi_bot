"""User facing handlers: start, help, settings, menu and statistics."""

from __future__ import annotations

import asyncio
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import (
    MENU_BUTTON_KEYS,
    admin_commands_keyboard,
    bot_selection_keyboard,
    chat_request_keyboard,
    language_menu,
    main_menu,
)
from app.core.config import settings
from app.core.i18n import SUPPORTED_LANGUAGES, resolve_language, t
from app.database.models import Chat, ReactionLog, User
from app.database.repositories import (
    AuditRepository,
    ChatBotRepository,
    ChatRepository,
    ReactionLogRepository,
    ReactionRepository,
    UserRepository,
)
from app.services.analytics_service import AnalyticsService
from app.services.monitoring_service import MonitoringService

router = Router(name="common")


class SelectChat(StatesGroup):
    waiting = State()


def user_language(db_user: User | None) -> str:
    if db_user is not None:
        return resolve_language(db_user.language)
    return resolve_language(settings.default_language)


def _menu_action(text: str) -> str | None:
    for language in SUPPORTED_LANGUAGES:
        for key in MENU_BUTTON_KEYS:
            if text == t(key, language):
                return key
    return None


def _is_admin(db_user: User | None) -> bool:
    from app.core.config import settings

    if db_user is not None and db_user.is_active and db_user.is_admin:
        return True
    return db_user is not None and db_user.id in settings.admin_id_list


def _chat_line(chat: Chat) -> str:
    status = "🟢" if chat.is_active and chat.monitoring_enabled else "⚪"
    mode = "🤖" if chat.reaction_mode == "auto" else "✋"
    handle = f" @{escape(chat.username)}" if chat.username else ""
    return (
        f"{status} {mode} <b>{escape(chat.title)}</b>{handle}\n"
        f"   <code>{chat.telegram_id}</code>"
    )


def _log_line(log: ReactionLog, language: str | None = None) -> str:
    icons = {
        "success": "✅",
        "failed": "❌",
        "pending": "⏳",
        "skipped": "⏭",
    }
    icon = icons.get(log.status, "•")
    status = t(f"status_{log.status}", language) if log.status in icons else log.status
    return (
        f"{icon} {log.emoji} <code>{log.telegram_chat_id}</code> / "
        f"#{log.message_id} — {status}"
    )


async def _bot_lines(bots: list[Bot]) -> list[str]:
    async def line(index: int, bot: Bot) -> str:
        try:
            me = await bot.get_me()
        except TelegramAPIError:
            return f"{index}. <code>{bot.id}</code>"
        label = f"@{escape(me.username)}" if me.username else f"<code>{me.id}</code>"
        return f"{index}. {label}"

    return await asyncio.gather(
        *(line(index, bot) for index, bot in enumerate(bots, start=1))
    )


async def _bot_lines(bots: list[Bot]) -> list[str]:
    async def line(index: int, bot: Bot) -> str:
        try:
            me = await bot.get_me()
        except TelegramAPIError:
            return f"{index}. <code>{bot.id}</code>"
        label = f"@{escape(me.username)}" if me.username else f"<code>{me.id}</code>"
        return f"{index}. {label}"

    return await asyncio.gather(
        *(line(index, bot) for index, bot in enumerate(bots, start=1))
    )


@router.message(CommandStart())
async def handle_start(
    message: Message,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = user_language(db_user)
    parts = [t("welcome", language), t("welcome_body", language)]
    bots = reaction_bots or []
    menu = main_menu(language, is_admin=_is_admin(db_user))
    if bots:
        parts.append(t("bot_list_title", language, count=len(bots)))
        parts.extend(await _bot_lines(bots))
        parts.append(t("bot_list_hint", language))
    parts.append(t("menu_hint", language))
    await message.answer("\n\n".join(parts), reply_markup=menu)


@router.message(Command("help"))
async def handle_help(message: Message, db_user: User | None = None) -> None:
    await message.answer(t("help", user_language(db_user)))


@router.message(Command("settings"))
async def handle_settings(message: Message, db_user: User | None = None) -> None:
    language = user_language(db_user)
    await message.answer(t("settings", language), reply_markup=language_menu(language))


@router.message(Command("stats"))
async def handle_stats(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = user_language(db_user)
    if not _is_admin(db_user):
        await message.answer(t("admin_only", language))
        return
    data = await AnalyticsService(session).overview(recent_limit=0)
    text = (
        f"{t('stats_title', language)}\n\n"
        f"{t('stat_users', language)}: <b>{data['users']}</b>\n"
        f"{t('stat_channels', language)}: <b>{data['channels']}</b>\n"
        f"{t('stat_groups', language)}: <b>{data['groups']}</b>\n"
        f"{t('stat_reactions', language)}: <b>{data['reactions_total']}</b>\n"
        f"{t('stat_success', language)}: <b>{data['reactions_success']}</b>\n"
        f"{t('stat_failed', language)}: <b>{data['reactions_failed']}</b>\n"
        f"{t('stat_pending', language)}: <b>{data['reactions_pending']}</b>\n"
        f"{t('stat_success_rate', language)}: <b>{data['success_rate']}%</b>"
    )
    await message.answer(text)


@router.message(Command("history"))
async def handle_history(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = user_language(db_user)
    logs_repo = ReactionLogRepository(session)
    if _is_admin(db_user):
        logs = await logs_repo.recent(15)
    else:
        owner_id = db_user.id if db_user is not None else None
        logs = await logs_repo.recent_for_owner(owner_id, 15) if owner_id else []
    if not logs:
        await message.answer(t("history_empty", language))
        return
    body = "\n".join(_log_line(log, language) for log in logs)
    await message.answer(f"{t('history_title', language)}\n\n{body}")


@router.callback_query(F.data.startswith("lang:"))
async def handle_language(
    callback: CallbackQuery, session: AsyncSession, db_user: User | None = None
) -> None:
    code = (callback.data or "").split(":", 1)[1]
    if code not in SUPPORTED_LANGUAGES:
        await callback.answer()
        return

    if db_user is not None:
        await UserRepository(session).set_language(db_user.id, code)
        await session.commit()
        db_user.language = code

    if callback.message is not None:
        try:
            await callback.message.edit_text(
                t("settings", code), reply_markup=language_menu(code)
            )
        except TelegramBadRequest:
            pass
    await callback.answer(t("language_changed", code))


def _callback_owner_id(callback: CallbackQuery, db_user: User | None) -> int:
    return db_user.id if db_user is not None else callback.from_user.id


async def _bot_label(bot: Bot, index: int) -> str:
    try:
        me = await bot.get_me()
    except TelegramAPIError:
        return f"Bot {index + 1}"
    return f"@{me.username}" if me.username else f"Bot {me.id}"


@router.callback_query(F.data == "botlist:")
async def handle_bot_list(
    callback: CallbackQuery,
    reaction_bots: list[Bot] | None = None,
    db_user: User | None = None,
) -> None:
    await callback.answer()
    if callback.message is None:
        return
    await callback.message.answer(
        t("register_bot_title", user_language(db_user)),
        reply_markup=await bot_selection_keyboard(reaction_bots or []),
    )


@router.callback_query(F.data.regexp(r"^bot:\d+$"))
async def handle_bot_selection(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    await callback.answer()
    language = user_language(db_user)
    if callback.message is None:
        return

    index = int((callback.data or "").split(":", 1)[1])
    bots = reaction_bots or []
    if index >= len(bots):
        await callback.message.answer(t("bot_not_available", language))
        return

    await state.set_state(SelectChat.waiting)
    await state.update_data(bot_index=index)
    await callback.message.answer(
        t("select_chat_prompt", language),
        reply_markup=chat_request_keyboard(language),
    )


@router.message(F.chat_shared, SelectChat.waiting)
async def handle_shared_chat(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = user_language(db_user)
    data = await state.get_data()
    await state.clear()
    index = int(data.get("bot_index", -1))
    bots = reaction_bots or []

    if index < 0 or index >= len(bots):
        await message.answer(
            t("bot_not_available", language), reply_markup=ReplyKeyboardRemove()
        )
        return

    shared = message.chat_shared
    owner_id = db_user.id if db_user is not None else message.from_user.id
    existing = await ChatRepository(session).get_by_telegram_id(shared.chat_id)
    if existing is not None and existing.owner_id not in (None, owner_id):
        await message.answer(
            t("not_found", language), reply_markup=ReplyKeyboardRemove()
        )
        return

    bot = bots[index]
    service = MonitoringService(session, [bot])
    try:
        chat = await service.register_chat(shared.chat_id, owner_id)
    except PermissionError:
        await message.answer(
            t("register_failed", language, reason=t("not_admin_chat", language)),
            reply_markup=ReplyKeyboardRemove(),
        )
        return
    except TelegramAPIError as exc:
        await message.answer(
            t("register_failed", language, reason=escape(str(exc))),
            reply_markup=ReplyKeyboardRemove(),
        )
        return
    except Exception as exc:  # pragma: no cover - defensive
        await message.answer(
            t("register_failed", language, reason=escape(str(exc))),
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    label = await _bot_label(bot, index)
    username: str | None = None
    try:
        me = await bot.get_me()
        username = me.username
    except TelegramAPIError:
        pass
    await ChatBotRepository(session).add(
        chat.id,
        index,
        telegram_id=getattr(bot, "id", None),
        username=username,
    )
    await AuditRepository(session).record(
        user_id=message.from_user.id,
        action="chat.bot.add",
        details=f"{chat.telegram_id} {label}",
    )
    await session.commit()
    await message.answer(
        t(
            "bot_channel_added",
            language,
            bot=escape(label.lstrip("@")),
            chat=escape(chat.title),
        ),
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(F.text, ~F.chat_shared)
async def handle_menu(
    message: Message,
    session: AsyncSession,
    db_user: User | None = None,
) -> None:
    language = user_language(db_user)
    action = _menu_action(message.text or "")

    if action is None:
        await message.answer(t("unknown_command", language))
        return

    admin_actions = {
        "btn_admin",
        "btn_channels",
        "btn_groups",
        "btn_stats",
        "btn_dashboard",
    }
    if action in admin_actions and not _is_admin(db_user):
        await message.answer(t("admin_only", language))
        return

    if action == "btn_help":
        await message.answer(t("help", language))
        return

    if action == "btn_settings":
        await message.answer(
            t("settings", language), reply_markup=language_menu(language)
        )
        return

    if action == "btn_admin":
        if not _is_admin(db_user):
            await message.answer(t("admin_only", language))
            return
        await message.answer(
            f"{t('admin_menu_title', language)}\n\n{t('admin_menu_body', language)}",
            reply_markup=admin_commands_keyboard(language),
        )
        return

    if action in {"btn_channels", "btn_groups"}:
        kind = "channel" if action == "btn_channels" else "group"
        owner_id = db_user.id if db_user is not None else None
        chats = (
            await ChatRepository(session).list_for_owner(owner_id, kind=kind)
            if owner_id
            else []
        )
        if not chats:
            await message.answer(t("no_chats", language))
            return
        body = "\n".join(_chat_line(chat) for chat in chats)
        await message.answer(f"{t('chats_title', language)}\n\n{body}")
        return

    if action == "btn_reactions":
        chats_repo = ChatRepository(session)
        owner_id = db_user.id if db_user is not None else None
        chats = await chats_repo.list_for_owner(owner_id) if owner_id else []
        if not chats:
            await message.answer(t("no_chats", language))
            return
        repo = ReactionRepository(session)
        lines: list[str] = []
        for chat in chats[:20]:
            emojis = [r.emoji for r in await repo.list_for_chat(chat.id)]
            pool = " ".join(emojis) if emojis else "—"
            lines.append(f"<b>{escape(chat.title)}</b>: {pool} ({chat.reaction_mode})")
        await message.answer("\n".join(lines))
        return

    if action in {"btn_stats", "btn_dashboard"}:
        data = await AnalyticsService(session).overview()
        lines = [
            t("dashboard_title", language),
            "",
            f"👥 {data['users']} | 📢 {data['channels']} | 👥 {data['groups']}",
            (
                f"😀 {data['reactions_total']} | ✅ {data['reactions_success']} | "
                f"❌ {data['reactions_failed']} | ⏳ {data['reactions_pending']}"
            ),
            f"📈 {data['success_rate']}%",
        ]
        if data["recent_logs"]:
            lines.append("")
            lines.append(t("history_title", language))
            lines.extend(_log_line(log, language) for log in data["recent_logs"][:5])
        await message.answer("\n".join(lines))
        return

    if action == "btn_history":
        logs_repo = ReactionLogRepository(session)
        if _is_admin(db_user):
            logs = await logs_repo.recent(15)
        else:
            owner_id = db_user.id if db_user is not None else None
            logs = await logs_repo.recent_for_owner(owner_id, 15) if owner_id else []
        if not logs:
            await message.answer(t("history_empty", language))
            return
        body = "\n".join(_log_line(log, language) for log in logs)
        await message.answer(f"{t('history_title', language)}\n\n{body}")


@router.callback_query(F.data.startswith("admincmd:"))
async def handle_admin_command(
    callback: CallbackQuery, session: AsyncSession, db_user: User | None = None
) -> None:
    language = user_language(db_user)
    if not _is_admin(db_user):
        await callback.answer(t("admin_only", language), show_alert=True)
        return

    key = (callback.data or "").split(":", 1)[1]
    if callback.message is None:
        await callback.answer()
        return

    if key in {"chats", "logs", "users"}:
        from app.bot.handlers import admin

        handlers = {
            "chats": admin.list_chats,
            "logs": admin.list_logs,
            "users": admin.list_users,
        }
        await handlers[key](callback.message, session, db_user)
    elif key == "config":
        await callback.message.answer(t("manage_config_usage", language))
    elif key == "reactions":
        await callback.message.answer(t("manage_reaction_usage", language))
    else:
        await callback.message.answer(t("admin_menu_body", language))
    await callback.answer()
