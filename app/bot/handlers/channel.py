"""Monitoring handlers for channel posts and forwarded group posts."""

from __future__ import annotations

from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError
from aiogram.types import ChatMemberUpdated, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import approval_keyboard
from app.core.config import settings
from app.core.i18n import resolve_language, t
from app.core.logging import get_logger
from app.database.repositories import AuditRepository, ChatBotRepository, UserRepository
from app.services.monitoring_service import MonitoringService, PostResult

logger = get_logger(__name__)
router = Router(name="monitoring")


def _is_forwarded(message: Message) -> bool:
    return bool(
        getattr(message, "forward_origin", None)
        or getattr(message, "forward_from_chat", None)
    )


async def _notify_approval(
    bot: Bot, result: PostResult, session: AsyncSession
) -> None:
    if result.chat is None or result.log is None:
        return

    language = settings.default_language
    if result.chat.owner_id:
        owner = await UserRepository(session).get_by_id(result.chat.owner_id)
        if owner is not None:
            language = resolve_language(owner.language)

    recipients: list[int] = []
    if result.chat.owner_id:
        recipients.append(result.chat.owner_id)

    if not recipients:
        logger.warning("No owner to notify for chat %s", result.chat.telegram_id)
        return

    text = (
        f"{t('new_post', language)}\n\n"
        f"📢 <b>{escape(result.chat.title)}</b>\n"
        f"🆔 <code>{result.log.telegram_chat_id}</code> / #{result.log.message_id}\n"
        f"{t('suggested_reaction', language, emoji=result.emoji)}\n\n"
        f"{t('approve_question', language)}"
    )
    for recipient in recipients:
        try:
            await bot.send_message(
                recipient,
                text,
                reply_markup=approval_keyboard(result.log.id, language),
            )
        except TelegramAPIError as exc:
            logger.warning("Could not notify admin %s: %s", recipient, exc)


@router.channel_post()
async def on_channel_post(
    message: Message, bot: Bot, session: AsyncSession, reaction_bots: list[Bot] | None = None
) -> None:
    service = MonitoringService(session, reaction_bots or [bot])
    result = await service.process_post(message.chat.id, message.message_id)
    if result.needs_approval:
        await _notify_approval(bot, result, session)


@router.message(F.chat.type.in_({"group", "supergroup"}), _is_forwarded)
async def on_group_post(
    message: Message, bot: Bot, session: AsyncSession, reaction_bots: list[Bot] | None = None
) -> None:
    service = MonitoringService(session, reaction_bots or [bot])
    result = await service.process_post(message.chat.id, message.message_id)
    if result.needs_approval:
        await _notify_approval(bot, result, session)





def _is_admin_status(status: object) -> bool:
    return status in {ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR}


async def _bot_index(bot: Bot, reaction_bots: list[Bot] | None) -> int:
    bot_id = getattr(bot, "id", None)
    for index, item in enumerate(reaction_bots or []):
        if getattr(item, "id", None) == bot_id:
            return index
    return 0


@router.my_chat_member(F.chat.type == "channel")
async def on_bot_added_to_channel(
    update: ChatMemberUpdated,
    bot: Bot,
    session: AsyncSession,
    reaction_bots: list[Bot] | None = None,
) -> None:
    new_status = update.new_chat_member.status
    old_status = update.old_chat_member.status
    if not _is_admin_status(new_status) or _is_admin_status(old_status):
        return

    actor = update.from_user
    if actor is None or actor.is_bot:
        return

    try:
        service = MonitoringService(session, reaction_bots or [bot])
        chat = await service.register_chat(update.chat.id, actor.id)
    except Exception as exc:
        logger.warning("Auto channel registration failed for %s: %s", update.chat.id, exc)
        try:
            await bot.send_message(
                actor.id,
                t(
                    "channel_add_failed",
                    settings.default_language,
                    reason=escape(str(exc)),
                ),
            )
        except TelegramAPIError:
            pass
        return

    me = await bot.get_me()
    await ChatBotRepository(session).add(
        chat.id,
        await _bot_index(bot, reaction_bots),
        telegram_id=me.id,
        username=me.username,
    )
    await AuditRepository(session).record(
        user_id=actor.id,
        action="chat.auto_register",
        details=f"{chat.telegram_id} {chat.title}",
    )
    await session.commit()

    language = settings.default_language
    owner = await UserRepository(session).get_by_id(actor.id)
    if owner is not None:
        language = resolve_language(owner.language)
    try:
        await bot.send_message(
            actor.id,
            t("channel_added", language, chat=escape(chat.title)),
        )
    except TelegramAPIError as exc:
        logger.warning("Could not notify channel owner %s: %s", actor.id, exc)
