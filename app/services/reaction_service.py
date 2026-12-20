"""Thin wrapper around Telegram's ``setMessageReaction`` Bot API method.

Only the official Bot API is used: the bot reacts as itself in chats where it
has been granted access. Personal userbot sessions are explicitly out of scope.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest, TelegramRetryAfter
from aiogram.types import ReactionTypeEmoji

from app.core.constants import is_valid_reaction
from app.core.logging import get_logger

logger = get_logger(__name__)

_ADMIN_STATUSES = {"creator", "administrator"}
_MEMBER_STATUSES = {"member", "restricted"}


@dataclass(slots=True)
class ReactResult:
    success: bool
    error: str | None = None
    successes: int = 0
    total: int = 1


class ReactionService:
    def __init__(self, bot: Bot | list[Bot]) -> None:
        self.bots = bot if isinstance(bot, list) else [bot]
        self.bot = self.bots[0]

    async def check_permissions(self, chat_id: int, kind: str) -> tuple[bool, str]:
        """Ensure at least one configured bot can react in the given chat."""

        errors: list[str] = []
        for bot in self.bots:
            ok, reason = await self._check_one(bot, chat_id, kind)
            if ok:
                return True, ""
            errors.append(reason)
        return False, "; ".join(e for e in errors if e) or "no bot can react"

    async def _check_one(self, bot: Bot, chat_id: int, kind: str) -> tuple[bool, str]:
        try:
            member = await bot.get_chat_member(chat_id, bot.id)
        except TelegramAPIError as exc:
            logger.warning("Permission check failed for %s: %s", chat_id, exc)
            return False, str(exc)

        status = getattr(member, "status", "")

        if kind == "channel":
            if status in _ADMIN_STATUSES:
                can_post = getattr(member, "can_post_messages", True)
                if can_post is False:
                    return False, "bot cannot post messages in the channel"
                return True, ""
            return False, "bot must be a channel administrator"

        if kind in {"group", "supergroup"}:
            if status in _ADMIN_STATUSES or status == "member":
                return True, ""
            if status == "restricted" and getattr(member, "can_send_messages", False):
                return True, ""
            return False, "bot must be a member of the group"

        return False, f"unsupported chat type: {kind}"

    async def send_reaction(
        self, chat_id: int, message_id: int, emoji: str | list[str]
    ) -> ReactResult:
        emojis = [emoji] if isinstance(emoji, str) else list(emoji)
        if not emojis:
            return ReactResult(False, "no reaction selected", 0, len(self.bots))
        invalid = [item for item in emojis if not is_valid_reaction(item)]
        if invalid:
            return ReactResult(
                False, f"unsupported reaction: {', '.join(invalid)}", 0, len(self.bots)
            )

        async def react(index: int, bot: Bot) -> tuple[int, list[str]]:
            bot_errors: list[str] = []
            for offset in range(len(emojis)):
                chosen = emojis[(index + offset) % len(emojis)]
                try:
                    await bot.set_message_reaction(
                        chat_id=chat_id,
                        message_id=message_id,
                        reaction=[ReactionTypeEmoji(emoji=chosen)],
                    )
                    logger.info(
                        "Reacted %s to %s/%s via bot %s",
                        chosen,
                        chat_id,
                        message_id,
                        bot.id,
                    )
                    return 1, bot_errors
                except TelegramBadRequest as exc:
                    bot_errors.append(str(exc))
                    if "REACTION_INVALID" not in str(exc).upper():
                        break
                except TelegramRetryAfter as exc:
                    logger.warning("Rate limited reacting to %s/%s", chat_id, message_id)
                    bot_errors.append(f"flood control, retry after {exc.retry_after}s")
                    break
                except TelegramAPIError as exc:
                    logger.warning("Failed to react to %s/%s: %s", chat_id, message_id, exc)
                    bot_errors.append(str(exc))
                    break
            return 0, bot_errors

        outcomes = await asyncio.gather(
            *(react(index, bot) for index, bot in enumerate(self.bots))
        )
        successes = sum(outcome[0] for outcome in outcomes)
        errors = [error for outcome in outcomes for error in outcome[1]]
        error = "; ".join(errors) or None
        if successes:
            return ReactResult(True, error, successes, len(self.bots))
        return ReactResult(False, error or "all bots failed", 0, len(self.bots))
