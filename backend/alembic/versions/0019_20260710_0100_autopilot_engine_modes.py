"""autopilot: engine_mode + keyword filters + skip_tests + cover_template

Revision ID: 0019
Revises: 0018
Create Date: 2026-07-10 01:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0019'
down_revision: str | None = '0018'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        'autopilot_settings',
        sa.Column('engine_mode', sa.String(length=32), nullable=False,
                  server_default='ai_screening'),
    )
    op.add_column(
        'autopilot_settings',
        sa.Column('include_keywords', postgresql.ARRAY(sa.String(length=64)),
                  nullable=False, server_default='{}'),
    )
    op.add_column(
        'autopilot_settings',
        sa.Column('exclude_keywords', postgresql.ARRAY(sa.String(length=64)),
                  nullable=False, server_default='{}'),
    )
    op.add_column(
        'autopilot_settings',
        sa.Column('skip_tests', sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        'autopilot_settings',
        sa.Column('cover_template', sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('autopilot_settings', 'cover_template')
    op.drop_column('autopilot_settings', 'skip_tests')
    op.drop_column('autopilot_settings', 'exclude_keywords')
    op.drop_column('autopilot_settings', 'include_keywords')
    op.drop_column('autopilot_settings', 'engine_mode')
