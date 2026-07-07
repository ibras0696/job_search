"""autopilot settings table

Revision ID: 0009
Revises: 0008
Create Date: 2026-06-22 00:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0009'
down_revision: str | None = '0008'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'autopilot_settings',
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('resume_id', sa.UUID(), nullable=True),
        sa.Column('role', sa.String(length=255), nullable=True),
        sa.Column('salary_from', sa.Integer(), nullable=True),
        sa.Column('stack', postgresql.ARRAY(sa.String(length=128)), nullable=False),
        sa.Column('remote_only', sa.Boolean(), nullable=False),
        sa.Column('daily_limit', sa.Integer(), nullable=False),
        sa.Column('cover_tone', sa.String(length=32), nullable=False),
        sa.Column('sources', postgresql.ARRAY(sa.String(length=64)), nullable=False),
        sa.Column('followup_enabled', sa.Boolean(), nullable=False),
        sa.Column('followup_days', sa.Integer(), nullable=False),
        sa.Column('followup_max_attempts', sa.Integer(), nullable=False),
        sa.Column('followup_mode', sa.String(length=32), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('owner_id'),
    )
    op.create_index(op.f('ix_autopilot_settings_owner_id'), 'autopilot_settings', ['owner_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_autopilot_settings_owner_id'), table_name='autopilot_settings')
    op.drop_table('autopilot_settings')
