"""Orchestrates channel monitoring, manual approval and reaction logging."""

from __future__ import annotations

from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import DEFAULT_REACTIONS, ReactionMode, ReactionStatus
from app.core.logging import get_logger
from app.database.models import Chat, ReactionLog
from app.database.repositories import (
    ChatBotRepository,
    ChatRepository,
    ReactionLogRepository,
    ReactionRepository,
)
from app.services.reaction_service import ReactionService, ReactResult

logger = get_logger(__name__)

_SUPPORTED_KINDS = {"channel", "group", "supergroup"}


@dataclass(slots=True)
class PostResult:
    status: str
    chat: Chat | None = None
    log: ReactionLog | None = None
    emoji: str | None = None

    @property
    def needs_approval(self) -> bool:
        return self.status == ReactionStatus.PENDING


class MonitoringService:
    def __init__(self, session: AsyncSession, bot: Bot | list[Bot]) -> None:
        self.session = session
        self.bots = bot if isinstance(bot, list) else [bot]
        self.bot = self.bots[0]
        self.reaction_service = ReactionService(self.bots)
        self.last_result: ReactResult | None = None
        self.chats = ChatRepository(session)
        self.chat_bots = ChatBotRepository(session)
        self.reactions = ReactionRepository(session)
        self.logs = ReactionLogRepository(session)

    def _variant_count(self, bot_count: int | None = None) -> int:
        count = bot_count if bot_count is not None else len(self.bots)
        return max(1, min(settings.reaction_variants, count))

    async def _bots_for_chat(self, chat: Chat) -> list[Bot]:
        indices = await self.chat_bots.bot_indices(chat.id)
        if not indices:
            return self.bots
        selected = [
            self.bots[index]
            for index in indices
            if 0 <= index < len(self.bots)
        ]
        return selected or self.bots

    async def _service_for_log(self, log: ReactionLog) -> ReactionService:
        chat = await self.chats.get_by_telegram_id(log.telegram_chat_id)
        bots = await self._bots_for_chat(chat) if chat is not None else self.bots
        self.reaction_service = ReactionService(bots)
        return self.reaction_service

    @staticmethod
    def _emoji_list(value: str) -> list[str]:
        return [emoji for emoji in value.split() if emoji] or list(DEFAULT_REACTIONS)

    async def register_chat(self, identifier: int | str, owner_id: int) -> Chat:
        """Fetch chat metadata, verify permissions and persist the chat."""

        telegram_chat = await self.bot.get_chat(identifier)
        kind = telegram_chat.type

        if kind not in _SUPPORTED_KINDS:
            raise ValueError("Only channels and groups can be registered")

        ok, reason = await self.reaction_service.check_permissions(
            telegram_chat.id, kind
        )
        if not ok:
            raise PermissionError(reason)

        chat = await self.chats.register(
            telegram_id=telegram_chat.id,
            title=telegram_chat.title or str(telegram_chat.id),
            kind=kind,
            username=telegram_chat.username,
            owner_id=owner_id,
            reaction_mode=settings.default_reaction_mode_value,
        )

        if not await self.reactions.list_for_chat(chat.id, active_only=False):
            for emoji in DEFAULT_REACTIONS:
                await self.reactions.add_for_chat(chat.id, emoji)

        await self.session.commit()
        logger.info("Registered chat %s (%s)", chat.telegram_id, chat.title)
        return chat

    async def process_post(
        self, telegram_chat_id: int, message_id: int
    ) -> PostResult:
        chat = await self.chats.get_by_telegram_id(telegram_chat_id)
        if chat is None or not chat.is_active or not chat.monitoring_enabled:
            return PostResult(status=ReactionStatus.SKIPPED)

        if await self.logs.already_reacted(telegram_chat_id, message_id):
            return PostResult(status=ReactionStatus.SKIPPED, chat=chat)

        bots = await self._bots_for_chat(chat)
        self.reaction_service = ReactionService(bots)
        emojis = await self.reactions.pick_many(chat.id, self._variant_count(len(bots)))
        emoji = " ".join(emojis)

        if chat.reaction_mode == ReactionMode.AUTO:
            result = await self.reaction_service.send_reaction(
                telegram_chat_id, message_id, emojis
            )
            self.last_result = result
            try:
                log = await self.logs.create(
                    telegram_chat_id=telegram_chat_id,
                    message_id=message_id,
                    emoji=emoji,
                    status=(
                        ReactionStatus.SUCCESS
                        if result.success
                        else ReactionStatus.FAILED
                    ),
                    source="auto",
                    chat_id=chat.id,
                    error=result.error,
                )
                await self.session.commit()
            except IntegrityError:
                await self.session.rollback()
                logger.warning(
                    "Concurrent success detected for %s/%s",
                    telegram_chat_id,
                    message_id,
                )
                return PostResult(status=ReactionStatus.SKIPPED, chat=chat)
            return PostResult(status=log.status, chat=chat, log=log, emoji=emoji)

        log = await self.logs.create(
            telegram_chat_id=telegram_chat_id,
            message_id=message_id,
            emoji=emoji,
            status=ReactionStatus.PENDING,
            source="manual",
            chat_id=chat.id,
        )
        await self.session.commit()
        logger.info("Queued reaction for approval: %s/%s", telegram_chat_id, message_id)
        return PostResult(
            status=ReactionStatus.PENDING, chat=chat, log=log, emoji=emoji
        )

    async def _resolve(
        self,
        log_id: int,
        status: str,
        *,
        approved_by: int,
        error: str | None = None,
    ) -> ReactionLog | None:
        log = await self.logs.get(log_id)
        if log is None:
            return None
        log.status = status
        log.approved_by = approved_by
        log.error = error
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            logger.warning(
                "Reaction for %s/%s was already successful",
                log.telegram_chat_id,
                log.message_id,
            )
            return None
        return log

    async def approve(self, log_id: int, approved_by: int) -> ReactionLog | None:
        log = await self.logs.get(log_id)
        if log is None or log.status != ReactionStatus.PENDING:
            return None

        emojis = self._emoji_list(log.emoji)
        service = await self._service_for_log(log)
        result = await service.send_reaction(
            log.telegram_chat_id, log.message_id, emojis
        )
        self.last_result = result
        return await self._resolve(
            log_id,
            ReactionStatus.SUCCESS if result.success else ReactionStatus.FAILED,
            approved_by=approved_by,
            error=result.error,
        )

    async def reject(self, log_id: int, approved_by: int) -> ReactionLog | None:
        log = await self.logs.get(log_id)
        if log is None or log.status != ReactionStatus.PENDING:
            return None
        return await self._resolve(
            log_id, ReactionStatus.SKIPPED, approved_by=approved_by
        )

    async def retry(self, log_id: int, approved_by: int) -> ReactionLog | None:
        log = await self.logs.get(log_id)
        if log is None:
            return None
        emojis = self._emoji_list(log.emoji)
        service = await self._service_for_log(log)
        result = await service.send_reaction(
            log.telegram_chat_id, log.message_id, emojis
        )
        self.last_result = result
        return await self._resolve(
            log_id,
            ReactionStatus.SUCCESS if result.success else ReactionStatus.FAILED,
            approved_by=approved_by,
            error=result.error,
        )


async def safe_get_chat(bot: Bot, identifier: int | str) -> str | None:
    """Best effort helper used for user facing error messages."""

    try:
        chat = await bot.get_chat(identifier)
        return chat.title
    except TelegramAPIError:
        return None
