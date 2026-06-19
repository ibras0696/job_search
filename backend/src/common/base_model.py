"""SQLAlchemy declarative base + shared model mixins (CONVENTIONS §1, TZ §6).

Every ORM model extends :class:`BaseDBModel`: UUID PK, created/updated timestamps,
and soft-delete (`deleted_at` / `is_deleted` / `soft_delete()`).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PgUUID  # noqa: N811
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column


class Base(DeclarativeBase):
    """Declarative base holding the shared metadata used by Alembic."""


class TimestampMixin:
    """`created_at` / `updated_at` columns, DB-managed."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class SoftDeleteMixin:
    """Soft-delete support: keep the row, flag it instead of physical delete."""

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def soft_delete(self) -> None:
        """Mark the row deleted without removing it from the table."""
        self.is_deleted = True
        self.deleted_at = datetime.now(UTC)


class BaseDBModel(Base, TimestampMixin, SoftDeleteMixin):
    """Abstract base every domain model inherits from."""

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    @declared_attr.directive
    def __tablename__(cls) -> str:  # noqa: N805
        return cls.__name__.lower()
