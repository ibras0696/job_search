"""chat_conversation: add resume_id context column

Revision ID: 0015
Revises: 0014
Create Date: 2026-06-23 03:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = '0015'
down_revision: str | None = '0014'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        'chat_conversation',
        sa.Column('resume_id', sa.UUID(), nullable=True),
    )
    op.create_foreign_key(
        'fk_chat_conversation_resume_id',
        'chat_conversation',
        'resume',
        ['resume_id'],
        ['id'],
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_chat_conversation_resume_id', 'chat_conversation', type_='foreignkey'
    )
    op.drop_column('chat_conversation', 'resume_id')
