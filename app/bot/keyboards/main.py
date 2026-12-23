"""Reply and inline keyboards for the bot."""

from __future__ import annotations

import asyncio

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import (
    CopyTextButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    KeyboardButtonRequestChat,
    ReplyKeyboardMarkup,
)

from app.core.i18n import t

MENU_BUTTON_KEYS: tuple[str, ...] = (
    "btn_dashboard",
    "btn_channels",
    "btn_groups",
    "btn_reactions",
    "btn_stats",
    "btn_history",
    "btn_settings",
    "btn_help",
    "btn_admin",
)


def main_menu(language: str, *, is_admin: bool = False) -> ReplyKeyboardMarkup:
    def row(*keys: str) -> list[KeyboardButton]:
        return [KeyboardButton(text=t(key, language)) for key in keys]

    keyboard = [
        row("btn_reactions", "btn_history"),
        row("btn_settings", "btn_help"),
    ]
    if is_admin:
        keyboard = [
            row("btn_dashboard", "btn_stats"),
            row("btn_history", "btn_reactions"),
            row("btn_channels", "btn_groups"),
            row("btn_settings", "btn_help"),
            row("btn_admin",),
        ]
    return ReplyKeyboardMarkup(
        keyboard=keyboard, resize_keyboard=True, input_field_placeholder="Reaksiyachi"
    )


def language_menu(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇿 O‘zbekcha", callback_data="lang:uz"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


async def bot_copy_keyboard(bots: list[Bot]) -> InlineKeyboardMarkup:
    async def button(index: int, bot: Bot) -> InlineKeyboardButton:
        try:
            me = await bot.get_me()
        except TelegramAPIError:
            label = f"Bot {index + 1}"
            copy = label
        else:
            label = f"@{me.username}" if me.username else f"Bot {me.id}"
            copy = f"@{me.username}" if me.username else label
        return InlineKeyboardButton(text=label, copy_text=CopyTextButton(text=copy))

    buttons = await asyncio.gather(
        *(button(index, bot) for index, bot in enumerate(bots))
    )
    return InlineKeyboardMarkup(inline_keyboard=[[item] for item in buttons])


def chat_request_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text=t("btn_select_channel", language),
                    request_chat=KeyboardButtonRequestChat(
                        request_id=1,
                        chat_is_channel=True,
                        chat_is_created=True,
                        request_title=True,
                        request_username=True,
                    ),
                )
            ],
            [
                KeyboardButton(
                    text=t("btn_select_group", language),
                    request_chat=KeyboardButtonRequestChat(
                        request_id=2,
                        chat_is_channel=False,
                        request_title=True,
                        request_username=True,
                    ),
                )
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def admin_commands_keyboard(language: str) -> InlineKeyboardMarkup:
    def button(key: str, action: str) -> InlineKeyboardButton:
        return InlineKeyboardButton(text=t(key, language), callback_data=f"admincmd:{action}")

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [button("btn_channels", "chats"), button("btn_history", "logs")],
            [button("btn_users", "users"), button("btn_settings", "config")],
            [button("btn_approval", "reactions"), button("btn_admin_commands", "help")],
        ]
    )


def approval_keyboard(
    log_id: int, language: str | None = None
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("btn_approve", language),
                    callback_data=f"approve:{log_id}",
                ),
                InlineKeyboardButton(
                    text=t("btn_reject", language),
                    callback_data=f"reject:{log_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=t("btn_retry", language), callback_data=f"retry:{log_id}"
                )
            ],
        ]
    )
