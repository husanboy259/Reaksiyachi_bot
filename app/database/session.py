"""Async database engine and session management."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlparse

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


def _database_target() -> str:
    parsed = urlparse(settings.database_url)
    host = parsed.hostname or "<missing>"
    port = parsed.port or 5432
    database = parsed.path.lstrip("/") or "<missing>"
    return f"{host}:{port}/{database}"


async def init_db() -> None:
    """Create tables for local development.

    In production prefer ``alembic upgrade head``; ``create_all`` is here so the
    project runs out of the box without a migration step.
    """

    from app.database.models import Base

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception:
        logger.exception(
            "Cannot connect to database at %s; check DATABASE_URL host",
            _database_target(),
        )
        raise
    logger.info("Database schema ensured")


@asynccontextmanager
async def polling_lock(key: int) -> AsyncIterator[None]:
    """Hold a PostgreSQL advisory lock so only one instance polls Telegram."""

    if engine.dialect.name != "postgresql":
        yield
        return

    async with engine.connect() as conn:
        raw_conn = await conn.get_raw_connection()
        pg_conn = raw_conn.driver_connection
        logger.info("Waiting for polling advisory lock %s", key)
        await pg_conn.execute("SELECT pg_advisory_lock($1)", key)
        logger.info("Polling advisory lock %s acquired", key)
        try:
            yield
        finally:
            try:
                await pg_conn.execute("SELECT pg_advisory_unlock($1)", key)
            except Exception:  # pragma: no cover - defensive
                logger.warning("Failed to release polling advisory lock %s", key)


async def dispose_engine() -> None:
    await engine.dispose()
