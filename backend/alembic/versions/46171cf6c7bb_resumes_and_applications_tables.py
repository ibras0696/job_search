"""resumes and applications tables

Revision ID: 46171cf6c7bb
Revises: 7da3362c0a49
Create Date: 2026-06-20 00:30:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '46171cf6c7bb'
down_revision: str | None = '7da3362c0a49'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'resume',
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column(
            'source_kind',
            sa.Enum('upload', 'text', name='resume_source_kind'),
            nullable=False,
        ),
        sa.Column('file_ref', sa.String(length=512), nullable=True),
        sa.Column('raw_text', sa.Text(), nullable=True),
        sa.Column('meta', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_resume_owner_id'), 'resume', ['owner_id'], unique=False)
    op.create_table(
        'application',
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('resume_id', sa.UUID(), nullable=False),
        sa.Column('vacancy_ref', sa.String(length=512), nullable=False),
        sa.Column('cover_letter', sa.Text(), nullable=True),
        sa.Column(
            'stage',
            sa.Enum(
                'draft', 'sent', 'viewed', 'replied', 'invited', 'rejected', 'failed',
                name='funnel_stage',
            ),
            nullable=False,
        ),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['resume_id'], ['resume.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_application_owner_id'), 'application', ['owner_id'], unique=False)
    op.create_index(op.f('ix_application_stage'), 'application', ['stage'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_application_stage'), table_name='application')
    op.drop_index(op.f('ix_application_owner_id'), table_name='application')
    op.drop_table('application')
    op.drop_index(op.f('ix_resume_owner_id'), table_name='resume')
    op.drop_table('resume')
    sa.Enum(name='funnel_stage').drop(op.get_bind(), checkfirst=True)
    sa.Enum(name='resume_source_kind').drop(op.get_bind(), checkfirst=True)
