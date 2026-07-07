"""ai auth types, defaults and limits

Revision ID: 0012
Revises: 0011
Create Date: 2026-06-23 02:00:00.000000
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "credential",
        sa.Column("auth_type", sa.String(length=32), server_default="api_key", nullable=False),
    )
    op.add_column(
        "credential",
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column(
        "platform_ai_provider",
        sa.Column("auth_type", sa.String(length=32), server_default="api_key", nullable=False),
    )
    op.create_table(
        "ai_limit_settings",
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("daily_calls_per_user", sa.Integer(), nullable=False),
        sa.Column("daily_input_chars_per_user", sa.Integer(), nullable=False),
        sa.Column("daily_output_chars_per_user", sa.Integer(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        sa.text(
            """
            INSERT INTO ai_limit_settings (
                enabled, daily_calls_per_user, daily_input_chars_per_user,
                daily_output_chars_per_user, id, is_deleted
            )
            VALUES (true, 100, 200000, 200000, '00000000-0000-4000-8000-000000000012', false)
            """
        )
    )


def downgrade() -> None:
    op.drop_table("ai_limit_settings")
    op.drop_column("platform_ai_provider", "auth_type")
    op.drop_column("credential", "is_default")
    op.drop_column("credential", "auth_type")
