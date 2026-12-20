"""Shared domain constants and validation helpers."""

from __future__ import annotations

from enum import StrEnum

# Reactions officially supported by the Telegram Bot API (setMessageReaction).
# The list is intentionally conservative and kept in sync with the public docs.
VALID_REACTIONS: tuple[str, ...] = (
    "👍", "👎", "❤", "🔥", "🥰", "👏", "😁", "🤔", "🤯", "😱",
    "🤬", "😢", "🎉", "🤩", "🤮", "💩", "🙏", "👌", "🕊", "🤡",
    "🥱", "🥴", "😍", "🐳", "❤‍🔥", "🌚", "🌭", "💯", "🤣", "⚡",
    "🍌", "🏆", "💔", "🤨", "😐", "🍓", "🍾", "💋", "🖕", "😈",
    "😴", "😭", "🤓", "👻", "👨‍💻", "👀", "🎃", "🙈", "😇", "😨",
    "🤝", "✍", "🤗", "🫡", "🎅", "🎄", "☃", "💅", "🤪", "🗿",
    "🆒", "💘", "🙉", "🦄", "😘", "💊", "🙊", "😎", "👾", "🤷‍♂",
    "🤷", "🤷‍♀", "😡",
)

DEFAULT_REACTIONS: tuple[str, ...] = ("🔥", "👍", "❤", "🎉", "👏")


class ReactionMode(StrEnum):
    MANUAL = "manual"
    AUTO = "auto"


class ChatKind(StrEnum):
    CHANNEL = "channel"
    GROUP = "group"
    SUPERGROUP = "supergroup"


class ReactionStatus(StrEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class TriggerSource(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"


def is_valid_reaction(emoji: str) -> bool:
    return emoji in VALID_REACTIONS
