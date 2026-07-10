"""autopilot: location + experience + preferences filter columns

Revision ID: 0018
Revises: 0017
Create Date: 2026-07-08 02:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0018'
down_revision: str | None = '0017'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('autopilot_settings', sa.Column('location', sa.String(length=120), nullable=True))
    op.add_column('autopilot_settings', sa.Column('experience', sa.String(length=32), nullable=True))
    op.add_column('autopilot_settings', sa.Column('preferences', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('autopilot_settings', 'preferences')
    op.drop_column('autopilot_settings', 'experience')
    op.drop_column('autopilot_settings', 'location')
