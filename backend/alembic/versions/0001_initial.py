"""initial empty baseline

Sprint 0 baseline. Tables are added by each module's owning sprint via
autogenerate. This revision exists so the migration chain has a root.

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-19 00:00:00
"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
