"""
Database connection module for IntelliDQ.

Provides:
- Async SQLAlchemy engine and session for FastAPI request handlers
- Sync SQLAlchemy engine and session for Celery workers
- Base declarative class for ORM models
- get_db() dependency for FastAPI
- health_check() for the health endpoint
- init_db() for development table creation

The engines are initialized lazily (on first use) so that tests can
override settings before any connection is made.
"""
from __future__ import annotations

from typing import AsyncGenerator, Generator

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, declarative_base, sessionmaker

Base = declarative_base()

# ── Engine singletons (initialized lazily) ────────────────────────────
_async_engine = None
_sync_engine = None
_AsyncSessionLocal = None
_SyncSessionLocal = None


def _get_async_engine():
    """Return (and lazily initialize) the async SQLAlchemy engine."""
    global _async_engine
    if _async_engine is None:
        from app.core.config import settings
        _async_engine = create_async_engine(
            settings.DATABASE_URL,
            echo=False,
            pool_pre_ping=True,
        )
    return _async_engine


def _get_sync_engine():
    """Return (and lazily initialize) the sync SQLAlchemy engine."""
    global _sync_engine
    if _sync_engine is None:
        from app.core.config import settings
        url = settings.DATABASE_URL
        # Strip async driver prefixes for synchronous use
        url = url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
        url = url.replace("sqlite+aiosqlite://", "sqlite://")
        _sync_engine = create_engine(url, echo=False, pool_pre_ping=True)
    return _sync_engine


def _get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    global _AsyncSessionLocal
    if _AsyncSessionLocal is None:
        _AsyncSessionLocal = async_sessionmaker(
            _get_async_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _AsyncSessionLocal


def _get_sync_session_factory() -> sessionmaker[Session]:
    global _SyncSessionLocal
    if _SyncSessionLocal is None:
        _SyncSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=_get_sync_engine(),
        )
    return _SyncSessionLocal


# ── FastAPI dependency ─────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields an async database session.
    Commits on success, rolls back on exception, always closes.
    """
    factory = _get_async_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Celery / sync dependency ───────────────────────────────────────────

def get_sync_db() -> Generator[Session, None, None]:
    """
    Synchronous DB session for use in Celery workers and scripts
    that cannot use async context.
    """
    factory = _get_sync_session_factory()
    db = factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# ── Utility functions ──────────────────────────────────────────────────

async def init_db() -> None:
    """
    Create all tables defined in Base.metadata.

    Development only — production always uses Alembic migrations.
    This is called from the FastAPI lifespan when ENVIRONMENT=development.
    """
    engine = _get_async_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def health_check() -> bool:
    """
    Execute a trivial query to verify the database is reachable.
    Returns True if the database responds, False otherwise.
    """
    try:
        engine = _get_async_engine()
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def reset_engines_for_testing() -> None:
    """
    Reset all engine singletons. Call this in test fixtures when you
    need to swap the DATABASE_URL (e.g. from PostgreSQL to SQLite).
    """
    global _async_engine, _sync_engine, _AsyncSessionLocal, _SyncSessionLocal
    _async_engine = None
    _sync_engine = None
    _AsyncSessionLocal = None
    _SyncSessionLocal = None
