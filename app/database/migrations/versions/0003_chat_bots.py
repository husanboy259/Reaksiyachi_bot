"""Store bot assignments per chat.

Revision ID: 0003_chat_bots
Revises: 0002_success_reaction_index
Create Date: 2026-12-21
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
from sqlalchemy import BigInteger, Column, ForeignKey, Integer, String, inspect

from app.database.models.base import BigIntType

revision: str = "0003_chat_bots"
down_revision: str | None = "0002_success_reaction_index"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _has_table() -> bool:
    return "chat_bots" in inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if _has_table():
        return
    op.create_table(
        "chat_bots",
        Column("id", Integer, primary_key=True, autoincrement=True),
        Column("chat_id", BigIntType, ForeignKey("chats.id", ondelete="CASCADE"), nullable=False),
        Column("bot_index", Integer, nullable=False),
        Column("telegram_id", BigInteger, nullable=True),
        Column("username", String(64), nullable=True),
    )
    op.create_index(
        "uq_chat_bots_chat_bot",
        "chat_bots",
        ["chat_id", "bot_index"],
        unique=True,
    )


def downgrade() -> None:
    if not _has_table():
        return
    op.drop_index("uq_chat_bots_chat_bot", table_name="chat_bots")
    op.drop_table("chat_bots")
