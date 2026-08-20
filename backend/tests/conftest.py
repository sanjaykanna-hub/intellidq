"""
Test configuration and shared fixtures for IntelliDQ backend tests.

Uses SQLite in-memory database for unit and API tests so no live
PostgreSQL instance is required during CI or local test runs.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker


# ── Override settings BEFORE any app modules that touch the DB are imported ──
import os
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("DATABASE_SYNC_URL", "sqlite:///./test.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-only-for-testing-not-for-production")
os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

# Reset lazy engines so they pick up the test DATABASE_URL
from app.database.connection import reset_engines_for_testing, Base
reset_engines_for_testing()

from app.main import app
from app.database.connection import get_db


# ── In-memory SQLite engine for tests ─────────────────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestingSessionLocal = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)



# pytest-asyncio manages the event loop automatically.
# Do not redefine event_loop here — causes DeprecationWarning in pytest-asyncio 0.23+.


@pytest_asyncio.fixture(scope="function")
async def test_db():
    """
    Create all tables before each test, yield a session, then drop all tables.
    Uses in-memory SQLite — no external DB required.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def async_client(test_db: AsyncSession):
    """
    HTTP client connected to the FastAPI test application.
    The real get_db dependency is overridden to use the in-memory test session.
    """
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()
