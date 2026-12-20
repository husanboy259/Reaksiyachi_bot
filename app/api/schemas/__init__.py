"""Pydantic schemas for the JSON admin API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    telegram_id: int
    title: str
    kind: str
    username: str | None = None
    is_active: bool
    monitoring_enabled: bool
    reaction_mode: str
    created_at: datetime


class ReactionLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    telegram_chat_id: int
    message_id: int
    emoji: str
    status: str
    source: str
    error: str | None = None
    created_at: datetime


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str | None = None
    full_name: str | None = None
    language: str
    is_admin: bool
    is_active: bool


class OverviewOut(BaseModel):
    users: int
    channels: int
    groups: int
    total_chats: int
    reactions_total: int
    reactions_success: int
    reactions_failed: int
    reactions_pending: int
    reactions_skipped: int
    success_rate: float


class ChatUpdate(BaseModel):
    is_active: bool | None = None
    monitoring_enabled: bool | None = None
    reaction_mode: str | None = Field(default=None, pattern="^(auto|manual)$")
    reactions: list[str] | None = None


class SettingIn(BaseModel):
    key: str = Field(min_length=1, max_length=64)
    value: str = Field(default="", max_length=4000)
