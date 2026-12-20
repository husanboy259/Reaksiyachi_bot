"""Async database engine and session management."""

from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

engine = create_async_engine(
    settings.database_url,
    echo=settings.sql_echo,
    pool_pre_ping=True,
)

SessionFactory = async_sessionmaker(
    engine, expire_on_commit=False, class_=AsyncSession
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI/aiogram dependency that yields a transactional session."""

    async with SessionFactory() as session:
        try:
            yield session
        except Exception:  # pragma: no cover - defensive rollback
            await session.rollback()
            raise


async def init_db() -> None:
    """Create tables for local development.

    In production prefer ``alembic upgrade head``; ``create_all`` is here so the
    project runs out of the box without a migration step.
    """

    from app.database.models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database schema ensured")


async def dispose_engine() -> None:
    await engine.dispose()
