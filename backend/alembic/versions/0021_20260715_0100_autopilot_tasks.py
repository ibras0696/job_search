"""autopilot: campaign tasks (target N applications) + per-platform resume

Revision ID: 0021
Revises: 0020
Create Date: 2026-07-15 01:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0021'
down_revision: str | None = '0020'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'autopilot_task',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False, server_default='Кампания'),
        sa.Column('target_count', sa.Integer(), nullable=False, server_default='30'),
        sa.Column('sent_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.String(length=16), nullable=False, server_default='active'),
        sa.Column('sources', postgresql.ARRAY(sa.String(length=64)), nullable=False,
                  server_default='{}'),
        sa.Column('source_resumes', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('engine_mode', sa.String(length=32), nullable=False,
                  server_default='ai_screening'),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_autopilot_task_owner_id', 'autopilot_task', ['owner_id'])
    op.create_index('ix_autopilot_task_status', 'autopilot_task', ['status'])
    op.add_column(
        'application',
        sa.Column('task_id', postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index('ix_application_task_id', 'application', ['task_id'])


def downgrade() -> None:
    op.drop_index('ix_application_task_id', table_name='application')
    op.drop_column('application', 'task_id')
    op.drop_index('ix_autopilot_task_status', table_name='autopilot_task')
    op.drop_index('ix_autopilot_task_owner_id', table_name='autopilot_task')
    op.drop_table('autopilot_task')
