"""interview sessions table

Revision ID: 37ea6efe33a4
Revises: 46171cf6c7bb
Create Date: 2026-06-20 01:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '37ea6efe33a4'
down_revision: str | None = '46171cf6c7bb'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'interview_session',
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('resume_id', sa.UUID(), nullable=False),
        sa.Column('vacancy_title', sa.String(length=255), nullable=False),
        sa.Column('vacancy_text', sa.Text(), nullable=False),
        sa.Column('model', sa.String(length=128), nullable=False),
        sa.Column('questions', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['resume_id'], ['resume.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_interview_session_owner_id'), 'interview_session', ['owner_id'], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_interview_session_owner_id'), table_name='interview_session')
    op.drop_table('interview_session')
