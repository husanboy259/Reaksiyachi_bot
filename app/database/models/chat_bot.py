"""Bots assigned to a chat by its owner."""

from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base, BigIntType, TimestampMixin


class ChatBot(Base, TimestampMixin):
    __tablename__ = "chat_bots"
    __table_args__ = (
        UniqueConstraint("chat_id", "bot_index", name="uq_chat_bots_chat_bot"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False
    )
    bot_index: Mapped[int] = mapped_column(Integer, nullable=False)
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<ChatBot chat={self.chat_id} index={self.bot_index}>"
