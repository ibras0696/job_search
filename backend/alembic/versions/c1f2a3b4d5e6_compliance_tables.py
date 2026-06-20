"""compliance consent + audit tables

Revision ID: c1f2a3b4d5e6
Revises: b5d0630f4f37
Create Date: 2026-06-20 15:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c1f2a3b4d5e6'
down_revision: str | None = 'b5d0630f4f37'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'compliance_consent',
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column(
            'consent_type',
            sa.Enum('personal_data', 'marketing', 'auto_apply', name='compliance_consent_type'),
            nullable=False,
        ),
        sa.Column('granted', sa.Boolean(), nullable=False),
        sa.Column('version', sa.String(length=64), nullable=False),
        sa.Column('granted_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_compliance_consent_consent_type'), 'compliance_consent', ['consent_type'], unique=False
    )
    op.create_index(
        op.f('ix_compliance_consent_owner_id'), 'compliance_consent', ['owner_id'], unique=False
    )

    op.create_table(
        'audit_event',
        sa.Column('owner_id', sa.UUID(), nullable=True),
        sa.Column('action', sa.String(length=128), nullable=False),
        sa.Column('entity_type', sa.String(length=64), nullable=False),
        sa.Column('entity_id', sa.String(length=128), nullable=True),
        sa.Column('meta', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_audit_event_action'), 'audit_event', ['action'], unique=False)
    op.create_index(op.f('ix_audit_event_owner_id'), 'audit_event', ['owner_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_audit_event_owner_id'), table_name='audit_event')
    op.drop_index(op.f('ix_audit_event_action'), table_name='audit_event')
    op.drop_table('audit_event')
    op.drop_index(op.f('ix_compliance_consent_owner_id'), table_name='compliance_consent')
    op.drop_index(op.f('ix_compliance_consent_consent_type'), table_name='compliance_consent')
    op.drop_table('compliance_consent')
    sa.Enum(name='compliance_consent_type').drop(op.get_bind(), checkfirst=True)
