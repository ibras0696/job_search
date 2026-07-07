"""Alembic environment - wired to the async engine + BaseDBModel metadata.

DB URL comes from ``src.config.settings`` (single source of truth). All module
models import here so autogenerate sees them.
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import async_engine_from_config
from sqlalchemy.pool import NullPool

from src.common.base_model import Base
from src.config import settings

# Import module models so their tables register on Base.metadata.
from src.modules.ai import models as _ai_models  # noqa: F401
from src.modules.applications import models as _applications_models  # noqa: F401
from src.modules.auth import models as _auth_models  # noqa: F401
from src.modules.autopilot import models as _autopilot_models  # noqa: F401
from src.modules.chat import models as _chat_models  # noqa: F401
from src.modules.compliance import models as _compliance_models  # noqa: F401
from src.modules.credentials import models as _credentials_models  # noqa: F401
from src.modules.interview import models as _interview_models  # noqa: F401
from src.modules.notifications import models as _notifications_models  # noqa: F401
from src.modules.resumes import models as _resumes_models  # noqa: F401

config = context.config

# Honour a URL injected by the caller (e.g. the test harness targets an isolated
# DB via cfg.set_main_option); otherwise fall back to the configured DSN.
_DB_URL = config.get_main_option("sqlalchemy.url") or settings.postgres_dsn
config.set_main_option("sqlalchemy.url", _DB_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=_DB_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def _do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        {"sqlalchemy.url": _DB_URL},
        prefix="sqlalchemy.",
        poolclass=NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(_do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
