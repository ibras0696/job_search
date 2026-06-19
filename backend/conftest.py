"""Test fixtures (TZ §18, CONVENTIONS §5).

A fresh uuid-suffixed PostgreSQL database is created per test session, Alembic
migrations run against it, and all tables are truncated between tests. Tests use
a REAL database, never mocked. External APIs (hh, LLM) are mocked at the adapter
boundary in the owning module's tests.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import TYPE_CHECKING

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.sql import text

from src.config import settings

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

# Derive a server URL (no specific db) from the configured DSN.
_BASE_DSN = settings.postgres_dsn
_TEST_DB = f"jobpilot_test_{uuid.uuid4().hex[:12]}"


def _admin_dsn() -> str:
    """DSN pointing at the default ``postgres`` maintenance database."""
    base, _, _ = _BASE_DSN.rpartition("/")
    return f"{base}/postgres"


def _test_dsn() -> str:
    base, _, _ = _BASE_DSN.rpartition("/")
    return f"{base}/{_TEST_DB}"


def _run_migrations(dsn: str) -> None:
    """Run Alembic migrations to head against ``dsn`` (called in a worker thread)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", dsn)
    command.upgrade(cfg, "head")


@pytest_asyncio.fixture(scope="session")
async def _engine() -> AsyncIterator:
    """Create an isolated test DB, run migrations, drop it at the end."""
    admin = create_async_engine(_admin_dsn(), isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(text(f'CREATE DATABASE "{_TEST_DB}"'))
    await admin.dispose()

    # Run Alembic migrations against the fresh DB. env.py uses asyncio.run, so
    # execute it in a worker thread to avoid nesting inside the test loop.
    await asyncio.to_thread(_run_migrations, _test_dsn())

    # NullPool: every connection is fresh, avoiding asyncpg "another operation in
    # progress" when function-scoped sessions reuse a pooled connection.
    engine = create_async_engine(_test_dsn(), poolclass=NullPool)
    yield engine
    await engine.dispose()

    admin = create_async_engine(_admin_dsn(), isolation_level="AUTOCOMMIT")
    async with admin.connect() as conn:
        await conn.execute(
            text(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                f"WHERE datname = '{_TEST_DB}' AND pid <> pg_backend_pid()"
            )
        )
        await conn.execute(text(f'DROP DATABASE IF EXISTS "{_TEST_DB}"'))
    await admin.dispose()


@pytest_asyncio.fixture(autouse=True)
async def _bind_uow_factory(_engine, monkeypatch):
    """Point the UnitOfWork's session factory at the test engine.

    Services run their writes inside ``UnitOfWork`` (CONVENTIONS §1), which
    lazy-imports ``async_session_factory``. Tests patch it so those commits hit
    the isolated test DB, not the configured one.
    """
    import src.infrastructure.database as db

    factory = async_sessionmaker(bind=_engine, expire_on_commit=False)
    monkeypatch.setattr(db, "async_session_factory", factory)


@pytest_asyncio.fixture
async def db_session(_engine) -> AsyncIterator[AsyncSession]:
    """Raw async session, with all tables truncated after the test."""
    factory = async_sessionmaker(bind=_engine, expire_on_commit=False)
    async with factory() as session:
        yield session

    async with _engine.begin() as conn:
        rows = await conn.execute(
            text(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        )
        tables = [r[0] for r in rows]
        if tables:
            quoted = ", ".join(f'"{t}"' for t in tables)
            await conn.execute(text(f"TRUNCATE {quoted} RESTART IDENTITY CASCADE"))


@pytest_asyncio.fixture
async def client(_engine) -> AsyncIterator[AsyncClient]:
    """httpx.AsyncClient wired to the ASGI app with the test DB injected."""
    from src.infrastructure.database import get_async_session
    from src.main import app

    factory = async_sessionmaker(bind=_engine, expire_on_commit=False)

    async def _override() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_async_session] = _override
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def random_email() -> str:
    """Unique email per call."""
    return f"user_{uuid.uuid4().hex[:10]}@example.com"
