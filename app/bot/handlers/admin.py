"""Administrative commands and reaction approval callbacks."""

from __future__ import annotations

from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import bot_copy_keyboard, chat_request_keyboard
from app.core.config import settings
from app.core.constants import ReactionStatus, is_valid_reaction
from app.core.i18n import t
from app.core.logging import get_logger
from app.database.models import BotSetting, User
from app.database.repositories import (
    AuditRepository,
    ChatBotRepository,
    ChatRepository,
    ReactionLogRepository,
    ReactionRepository,
    SettingsRepository,
    UserRepository,
)
from app.services.monitoring_service import MonitoringService
from app.services.reaction_service import ReactionService

logger = get_logger(__name__)
router = Router(name="admin")


class RegisterChat(StatesGroup):
    waiting = State()


def is_admin(db_user: User | None, user_id: int | None) -> bool:
    if db_user is not None:
        return db_user.is_active
    return user_id is not None


def is_manager(db_user: User | None, user_id: int | None) -> bool:
    if db_user is not None:
        return db_user.is_active and db_user.is_admin
    return user_id in settings.admin_id_list


def _language(db_user: User | None) -> str:
    from app.core.i18n import resolve_language


    if db_user is not None:
        return resolve_language(db_user.language)
    return resolve_language(settings.default_language)


async def _reply_callback(callback: CallbackQuery, text: str) -> None:
    if callback.message is not None:
        await callback.message.answer(text)
    else:
        await callback.answer(text)



@router.message(Command("register"))
async def start_register(
    message: Message,
    state: FSMContext,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = _language(db_user)
    if not is_admin(db_user, message.from_user.id if message.from_user else None):
        await message.answer(t("admin_only", language))
        return
    await state.set_state(RegisterChat.waiting)
    parts = [t("register_usage", language)]
    bots = reaction_bots or []
    if bots:
        parts.append(t("register_add_bots", language))
        await message.answer(
            "\n\n".join(parts), reply_markup=await bot_copy_keyboard(bots)
        )
        await message.answer(
            t("select_chat_prompt", language),
            reply_markup=chat_request_keyboard(language),
        )
        return
    await message.answer("\n\n".join(parts))



async def _finish_register(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    bot: Bot,
    db_user: User | None,
    reaction_bots: list[Bot] | None,
    identifier: int | str,
    *,
    remove_keyboard: bool = False,
) -> None:
    language = _language(db_user)
    await state.clear()
    bots = reaction_bots or [bot]
    actor = message.from_user.id if message.from_user else 0
    service = MonitoringService(session, bots)
    try:
        chat = await service.register_chat(identifier, actor)
    except PermissionError:
        await message.answer(
            t("register_failed", language, reason=t("not_admin_chat", language)),
            reply_markup=ReplyKeyboardRemove() if remove_keyboard else None,
        )
        return
    except TelegramAPIError as exc:
        await message.answer(
            t("register_failed", language, reason=escape(str(exc))),
            reply_markup=ReplyKeyboardRemove() if remove_keyboard else None,
        )
        return
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Chat registration failed")
        await message.answer(
            t("register_failed", language, reason=escape(str(exc))),
            reply_markup=ReplyKeyboardRemove() if remove_keyboard else None,
        )
        return

    links = ChatBotRepository(session)
    for index, item in enumerate(bots):
        username: str | None = None
        try:
            me = await item.get_me()
            username = me.username
        except TelegramAPIError:
            pass
        await links.add(
            chat.id,
            index,
            telegram_id=getattr(item, "id", None),
            username=username,
        )
    await AuditRepository(session).record(
        user_id=actor,
        action="chat.register",
        details=f"{chat.telegram_id} {chat.title}",
    )
    await session.commit()

    await message.answer(
        f"{t('register_ok', language)}\n\n"
        f"<b>{escape(chat.title)}</b>\n<code>{chat.telegram_id}</code>\n\n"
        f"{t('reactions_all_bots', language, count=len(bots))}",
        reply_markup=ReplyKeyboardRemove() if remove_keyboard else None,
    )


@router.message(RegisterChat.waiting, F.text & ~F.text.startswith("/"))
async def receive_chat(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    bot: Bot,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = _language(db_user)
    raw = (message.text or "").strip()

    identifier: int | str
    if raw.startswith("@") and len(raw) > 1:
        identifier = raw
    elif raw.lstrip("-").isdigit():
        identifier = int(raw)
    else:
        await message.answer(
            t("register_failed", language, reason=t("invalid_identifier", language))
        )
        return

    await _finish_register(
        message, state, session, bot, db_user, reaction_bots, identifier
    )


@router.message(RegisterChat.waiting, F.chat_shared)
async def receive_shared_chat(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
    bot: Bot,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = _language(db_user)
    if not is_admin(db_user, message.from_user.id if message.from_user else None):
        await message.answer(
            t("admin_only", language), reply_markup=ReplyKeyboardRemove()
        )
        return
    shared = message.chat_shared
    existing = await ChatRepository(session).get_by_telegram_id(shared.chat_id)
    actor = message.from_user.id if message.from_user else 0
    if existing is not None and existing.owner_id not in (None, actor):
        await message.answer(
            t("not_found", language), reply_markup=ReplyKeyboardRemove()
        )
        return
    await _finish_register(
        message,
        state,
        session,
        bot,
        db_user,
        reaction_bots,
        shared.chat_id,
        remove_keyboard=True,
    )



@router.message(Command("cancel"), StateFilter(RegisterChat.waiting))
async def cancel_register(
    message: Message, state: FSMContext, db_user: User | None = None
) -> None:
    await state.clear()
    await message.answer(t("cancelled", _language(db_user)))


@router.callback_query(F.data.regexp(r"^(approve|reject|retry):\d+$"))
async def handle_approval(
    callback: CallbackQuery,
    session: AsyncSession,
    bot: Bot,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = _language(db_user)
    if not is_admin(db_user, callback.from_user.id):
        await callback.answer(t("admin_only", language), show_alert=True)
        return

    await callback.answer()

    action, raw_id = (callback.data or "").split(":", 1)
    log_id = int(raw_id)
    service = MonitoringService(session, reaction_bots or [bot])
    actor = callback.from_user.id

    if action == "approve":
        log = await service.approve(log_id, actor)
    elif action == "reject":
        log = await service.reject(log_id, actor)
    else:
        log = await service.retry(log_id, actor)

    if log is None:
        await _reply_callback(callback, t("approval_not_found", language))
        return

    await AuditRepository(session).record(
        user_id=actor,
        action=f"reaction.{action}",
        details=f"log={log.id} status={log.status}",
    )
    await session.commit()

    if log.status == ReactionStatus.SUCCESS:
        result = service.last_result
        if result is not None and result.total > 1:
            await _reply_callback(
                callback,
                t(
                    "reactions_sent",
                    language,
                    successes=result.successes,
                    total=result.total,
                ),
            )
        else:
            await _reply_callback(callback, t("approval_success", language))
    elif log.status == ReactionStatus.SKIPPED:
        await _reply_callback(callback, t("approval_rejected", language))
    else:
        await _reply_callback(
            callback,
            t(
                "reaction_failed",
                language,
                error=log.error or t("unknown_error", language),
            ),
        )

    if callback.message is not None:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except TelegramAPIError:
            pass


@router.message(Command("react"))
async def manual_react(
    message: Message,
    session: AsyncSession,
    bot: Bot,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = _language(db_user)
    if not is_admin(db_user, message.from_user.id if message.from_user else None):
        await message.answer(t("admin_only", language))
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or message.reply_to_message is None:
        await message.answer(t("react_usage", language))
        return

    emoji = parts[1].strip()
    if not is_valid_reaction(emoji):
        await message.answer(t("invalid_reaction", language))
        return

    repo = ChatRepository(session)
    chat = await repo.get_by_telegram_id(message.chat.id)
    if chat is None or not chat.is_active:
        await message.answer(t("chat_not_registered", language))
        return

    actor = message.from_user.id if message.from_user else 0
    target = message.reply_to_message
    logs = ReactionLogRepository(session)
    if await logs.already_reacted(message.chat.id, target.message_id):
        await message.answer(t("already_reacted", language))
        return

    result = await ReactionService(reaction_bots or [bot]).send_reaction(
        message.chat.id, target.message_id, emoji
    )
    try:
        await logs.create(
            telegram_chat_id=message.chat.id,
            message_id=target.message_id,
            emoji=emoji,
            status=ReactionStatus.SUCCESS if result.success else ReactionStatus.FAILED,
            source="manual",
            chat_id=chat.id,
            error=result.error,
            approved_by=actor,
        )
        await session.commit()
    except IntegrityError:
        await session.rollback()
        await message.answer(t("already_reacted", language))
        return
    if result.success:
        if result.total > 1:
            await message.answer(
                t(
                    "reactions_sent",
                    language,
                    successes=result.successes,
                    total=result.total,
                )
            )
        else:
            await message.answer(t("approval_success", language))
    else:
        await message.answer(
            t(
                "reaction_failed",
                language,
                error=result.error or t("unknown_error", language),
            )
        )


def _parse_bool(value: str) -> bool | None:
    normalized = value.strip().lower()
    if normalized in {"on", "1", "true", "yes"}:
        return True
    if normalized in {"off", "0", "false", "no"}:
        return False
    return None


def _command_name(text: str | None) -> str:
    return (text or "").split(maxsplit=1)[0].lstrip("/").split("@", 1)[0].lower()


async def _find_chat(repo: ChatRepository, raw: str):
    if raw.lstrip("-").isdigit():
        chat = await repo.get(int(raw))
        if chat is not None:
            return chat
        return await repo.get_by_telegram_id(int(raw))
    return await repo.get_by_username(raw)


async def _manager_guard(message: Message, db_user: User | None) -> str | None:
    language = _language(db_user)
    if not is_manager(db_user, message.from_user.id if message.from_user else None):
        await message.answer(t("admin_only", language))
        return None
    return language


@router.message(Command("chats"))
async def list_chats(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    chats = await ChatRepository(session).list_all()
    if not chats:
        await message.answer(t("no_chats", language))
        return
    lines = []
    for chat in chats:
        flag = "🟢" if chat.is_active else "⚪"
        monitor = "🤖" if chat.monitoring_enabled else "✋"
        lines.append(
            f"{flag}{monitor} <b>{escape(chat.title)}</b> "
            f"[<code>{chat.id}</code>] <code>{chat.telegram_id}</code> "
            f"({chat.reaction_mode})"
        )
    await message.answer(f"{t('chats_title', language)}\n\n" + "\n".join(lines))


@router.message(Command("chat"))
async def manage_chat(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    parts = (message.text or "").split(maxsplit=3)
    if len(parts) < 4:
        await message.answer(t("manage_chat_usage", language))
        return

    repo = ChatRepository(session)
    chat = await _find_chat(repo, parts[1])
    if chat is None:
        await message.answer(t("not_found", language))
        return

    action = parts[2].lower()
    value = parts[3].strip()
    actor = message.from_user.id if message.from_user else 0

    if action == "mode":
        if value not in {"auto", "manual"}:
            await message.answer(t("invalid_argument", language))
            return
        await repo.set_reaction_mode(chat.id, value)
    elif action in {"monitor", "active"}:
        enabled = _parse_bool(value)
        if enabled is None:
            await message.answer(t("invalid_argument", language))
            return
        if action == "monitor":
            await repo.set_monitoring(chat.id, enabled)
        else:
            await repo.set_active(chat.id, enabled)
    elif action == "reactions":
        emojis = value.split()
        if not emojis or any(not is_valid_reaction(emoji) for emoji in emojis):
            await message.answer(t("invalid_reaction", language))
            return
        await ReactionRepository(session).replace_for_chat(chat.id, emojis)
    else:
        await message.answer(t("manage_chat_usage", language))
        return

    await AuditRepository(session).record(
        user_id=actor,
        action=f"chat.{action}",
        details=f"{chat.id} {chat.telegram_id} {value}",
    )
    await session.commit()
    await message.answer(t("chat_updated", language))


@router.message(Command("logs"))
async def list_logs(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    parts = (message.text or "").split()
    status = parts[1].lower() if len(parts) > 1 else None
    if status and status not in {"success", "failed", "pending", "skipped"}:
        await message.answer(t("invalid_argument", language))
        return
    logs = await ReactionLogRepository(session).recent(25)
    if status:
        logs = [log for log in logs if log.status == status]
    if not logs:
        await message.answer(t("logs_empty", language))
        return
    from app.bot.handlers.common import _log_line

    body = "\n".join(_log_line(log, language) for log in logs)
    await message.answer(f"{t('history_title', language)}\n\n{body}")


@router.message(Command("users"))
async def list_users(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    users = await UserRepository(session).list_paginated(limit=50)
    if not users:
        await message.answer(t("users_empty", language))
        return
    lines = []
    for user in users:
        role = "admin" if user.is_admin else "user"
        state = "on" if user.is_active else "off"
        name = escape(user.full_name or user.username or str(user.id))
        lines.append(f"<code>{user.id}</code> {name} — {role}/{state}")
    await message.answer("\n".join(lines))


@router.message(Command("user"))
async def manage_user(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    parts = (message.text or "").split(maxsplit=3)
    if len(parts) < 4 or not parts[1].lstrip("-").isdigit() or parts[2].lower() not in {"admin", "active"}:
        await message.answer(t("manage_user_usage", language))
        return
    enabled = _parse_bool(parts[3])
    if enabled is None:
        await message.answer(t("invalid_argument", language))
        return
    repo = UserRepository(session)
    user = await repo.get_by_id(int(parts[1]))
    if user is None:
        await message.answer(t("not_found", language))
        return
    if parts[2].lower() == "admin":
        await repo.set_admin(user.id, enabled)
    else:
        await repo.set_active(user.id, enabled)
    await AuditRepository(session).record(
        user_id=message.from_user.id if message.from_user else 0,
        action=f"user.{parts[2].lower()}",
        details=f"{user.id}={enabled}",
    )
    await session.commit()
    await message.answer(t("chat_updated", language))


@router.message(Command("config"))
async def save_config(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3:
        await message.answer(t("manage_config_usage", language))
        return
    key = parts[1].strip()
    value = parts[2].strip()
    if not key:
        await message.answer(t("invalid_argument", language))
        return
    await SettingsRepository(session).set(key, value)
    await session.commit()
    await message.answer(t("config_saved", language))


@router.message(Command("configdel"))
async def delete_config(
    message: Message, session: AsyncSession, db_user: User | None = None
) -> None:
    language = await _manager_guard(message, db_user)
    if language is None:
        return
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer(t("manage_config_usage", language))
        return
    repo = SettingsRepository(session)
    key = parts[1].strip()
    setting = await session.get(BotSetting, key)
    if setting is None:
        await message.answer(t("not_found", language))
        return
    await repo.delete(setting)
    await session.commit()
    await message.answer(t("config_deleted", language))


@router.message(Command("approve", "reject", "retry"))
async def resolve_log_command(
    message: Message,
    session: AsyncSession,
    bot: Bot,
    db_user: User | None = None,
    reaction_bots: list[Bot] | None = None,
) -> None:
    language = _language(db_user)
    if not is_admin(db_user, message.from_user.id if message.from_user else None):
        await message.answer(t("admin_only", language))
        return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer(t("manage_reaction_usage", language))
        return
    action = _command_name(parts[0])
    service = MonitoringService(session, reaction_bots or [bot])
    actor = message.from_user.id if message.from_user else 0
    if action == "approve":
        log = await service.approve(int(parts[1]), actor)
    elif action == "reject":
        log = await service.reject(int(parts[1]), actor)
    else:
        log = await service.retry(int(parts[1]), actor)
    if log is None:
        await message.answer(t("approval_not_found", language))
        return
    await AuditRepository(session).record(
        user_id=actor,
        action=f"reaction.{action}",
        details=f"log={log.id} status={log.status}",
    )
    await session.commit()
    if log.status == ReactionStatus.SUCCESS:
        result = service.last_result
        if result is not None and result.total > 1:
            await message.answer(
                t(
                    "reactions_sent",
                    language,
                    successes=result.successes,
                    total=result.total,
                )
            )
        else:
            await message.answer(t("approval_success", language))
    elif log.status == ReactionStatus.SKIPPED:
        await message.answer(t("approval_rejected", language))
    else:
        await message.answer(
            t(
                "reaction_failed",
                language,
                error=log.error or t("unknown_error", language),
            )
        )


