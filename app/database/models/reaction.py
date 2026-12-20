"""Per-chat reaction configuration (the allowed emoji pool)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.models.base import Base, BigIntType, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.chat import Chat


class Reaction(Base, TimestampMixin):
    __tablename__ = "reactions"
    __table_args__ = (UniqueConstraint("chat_id", "emoji", name="uq_chat_emoji"),)

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False, index=True
    )
    emoji: Mapped[str] = mapped_column(String(16), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    chat: Mapped[Chat] = relationship(back_populates="reactions")

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Reaction chat_id={self.chat_id} emoji={self.emoji!r}>"
