"""Audit trail of every reaction attempt."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base, BigIntType, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.chat import Chat


class ReactionLog(Base, TimestampMixin):
    __tablename__ = "reaction_logs"
    __table_args__ = (
        Index(
            "uq_reaction_logs_success_per_message",
            "telegram_chat_id",
            "message_id",
            unique=True,
            sqlite_where=text("status = 'success'"),
            postgresql_where=text("status = 'success'"),
        ),
    )

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    chat_id: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("chats.id", ondelete="CASCADE"), nullable=True, index=True
    )
    telegram_chat_id: Mapped[int] = mapped_column(BigIntType, nullable=False, index=True)
    message_id: Mapped[int] = mapped_column(BigIntType, nullable=False)
    emoji: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    source: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by: Mapped[int | None] = mapped_column(BigIntType, nullable=True)

    chat: Mapped[Chat | None] = relationship(back_populates="logs")

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return (
            f"<ReactionLog chat={self.telegram_chat_id} msg={self.message_id} "
            f"emoji={self.emoji!r} status={self.status}>"
        )
