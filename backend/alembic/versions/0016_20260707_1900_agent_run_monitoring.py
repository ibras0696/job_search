"""monitoring: agent_run journal for autopilot/status-sync observability

Revision ID: 0016
Revises: 0015
Create Date: 2026-07-07 19:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0016'
down_revision: str | None = '0015'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'agent_run',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('kind', sa.String(length=32), nullable=False),
        sa.Column('trigger', sa.String(length=16), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('searched', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('screened_kept', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('screened_rejected', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('sent', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('skipped', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('breakdown', postgresql.JSONB(astext_type=sa.Text()), nullable=False,
                  server_default='{}'),
        sa.Column('error', sa.String(length=512), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'),
                  nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_agent_run_owner_id', 'agent_run', ['owner_id'])
    op.create_index('ix_agent_run_kind', 'agent_run', ['kind'])
    op.create_index('ix_agent_run_status', 'agent_run', ['status'])
    # The dashboard reads a single owner's recent runs newest-first constantly.
    op.create_index('ix_agent_run_owner_created', 'agent_run', ['owner_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_agent_run_owner_created', table_name='agent_run')
    op.drop_index('ix_agent_run_status', table_name='agent_run')
    op.drop_index('ix_agent_run_kind', table_name='agent_run')
    op.drop_index('ix_agent_run_owner_id', table_name='agent_run')
    op.drop_table('agent_run')
