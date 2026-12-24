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


async def bot_copy_keyboard(bots: list[Bot], *, columns: int = 5) -> InlineKeyboardMarkup:
    async def button(index: int, bot: Bot) -> InlineKeyboardButton:
        label = f"{index + 1}-bot"
        copy = label
        try:
            me = await bot.get_me()
        except TelegramAPIError:
            pass
        else:
            if me.username:
                copy = f"@{me.username}"
        return InlineKeyboardButton(text=label, copy_text=CopyTextButton(text=copy))

    buttons = await asyncio.gather(
        *(button(index, bot) for index, bot in enumerate(bots))
    )
    rows = [buttons[i : i + columns] for i in range(0, len(buttons), columns)]
    return InlineKeyboardMarkup(inline_keyboard=rows)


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


def add_to_channel_keyboard(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t("btn_add_to_channel", language),
                    callback_data="add_channel_bots",
                )
            ]
        ]
    )


async def bot_add_deeplink_keyboard(bots: list[Bot], *, columns: int = 5) -> InlineKeyboardMarkup:
    async def button(index: int, bot: Bot) -> InlineKeyboardButton | None:
        try:
            me = await bot.get_me()
        except TelegramAPIError:
            return None
        if not me.username:
            return None
        url = (
            f"https://t.me/{me.username}"
            "?startchannel&admin=post_messages+edit_messages+delete_messages"
        )
        return InlineKeyboardButton(text=f"{index + 1}-bot", url=url)

    items = await asyncio.gather(*(button(index, bot) for index, bot in enumerate(bots)))
    buttons = [item for item in items if item is not None]
    rows = [buttons[i : i + columns] for i in range(0, len(buttons), columns)]
    return InlineKeyboardMarkup(inline_keyboard=rows)
