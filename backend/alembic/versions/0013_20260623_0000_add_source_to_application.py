"""add source to application

Revision ID: 0013
Revises: 0012
Create Date: 2026-06-23 00:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0013'
down_revision: str | None = '0012'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('application', sa.Column('source', sa.String(length=64), nullable=True))
    op.create_index(op.f('ix_application_source'), 'application', ['source'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_application_source'), table_name='application')
    op.drop_column('application', 'source')
