"""Channels and groups connected to the bot."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base, BigIntType, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.reaction import Reaction
    from app.database.models.reaction_log import ReactionLog
    from app.database.models.user import User


class Chat(Base, TimestampMixin):
    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(
        BigIntType, unique=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="channel")
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    monitoring_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    reaction_mode: Mapped[str] = mapped_column(
        String(16), default="manual", nullable=False
    )
    owner_id: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    owner: Mapped[User | None] = relationship(back_populates="chats")
    reactions: Mapped[list[Reaction]] = relationship(
        back_populates="chat", cascade="all, delete-orphan", lazy="selectin"
    )
    logs: Mapped[list[ReactionLog]] = relationship(
        back_populates="chat", cascade="all, delete-orphan"
    )

    @property
    def is_channel(self) -> bool:
        return self.kind == "channel"

    @property
    def is_group(self) -> bool:
        return self.kind in {"group", "supergroup"}

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Chat id={self.telegram_id} title={self.title!r} kind={self.kind}>"
