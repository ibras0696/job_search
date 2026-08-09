"""autopilot: dedicated platform hh resume hash for Mode 3

Revision ID: 0020
Revises: 0019
Create Date: 2026-07-12 01:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0020'
down_revision: str | None = '0019'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        'autopilot_settings',
        sa.Column('autopilot_hh_resume_hash', sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('autopilot_settings', 'autopilot_hh_resume_hash')
