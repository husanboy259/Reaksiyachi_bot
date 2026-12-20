"""Prevent duplicate successful reactions per message.

Revision ID: 0002_success_reaction_index
Revises: 0001_initial
Create Date: 2026-12-19
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
from sqlalchemy import inspect, text

revision: str = "0002_success_reaction_index"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INDEX_NAME = "uq_reaction_logs_success_per_message"
SUCCESS_ONLY = text("status = 'success'")


def _has_index() -> bool:
    inspector = inspect(op.get_bind())
    return any(
        index["name"] == INDEX_NAME for index in inspector.get_indexes("reaction_logs")
    )


def upgrade() -> None:
    if _has_index():
        return
    op.create_index(
        INDEX_NAME,
        "reaction_logs",
        ["telegram_chat_id", "message_id"],
        unique=True,
        sqlite_where=SUCCESS_ONLY,
        postgresql_where=SUCCESS_ONLY,
    )


def downgrade() -> None:
    if _has_index():
        op.drop_index(INDEX_NAME, table_name="reaction_logs")
