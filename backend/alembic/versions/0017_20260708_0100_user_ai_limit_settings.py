"""user ai limit settings

Revision ID: 0017
Revises: 0016
Create Date: 2026-07-08 01:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_ai_limit_settings",
        sa.Column("owner_id", sa.UUID(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("daily_calls", sa.Integer(), nullable=False),
        sa.Column("daily_input_chars", sa.Integer(), nullable=False),
        sa.Column("daily_output_chars", sa.Integer(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("owner_id", name="uq_user_ai_limit_settings_owner"),
    )
    op.create_index(
        op.f("ix_user_ai_limit_settings_owner_id"),
        "user_ai_limit_settings",
        ["owner_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_user_ai_limit_settings_owner_id"), table_name="user_ai_limit_settings")
    op.drop_table("user_ai_limit_settings")
