"""Add role column to users table for RBAC.

Revision ID: 20261126_add_user_role
Revises: 20261126_unique_review_match_result
Create Date: 2026-11-26
"""

from alembic import op
import sqlalchemy as sa


revision = "20261126_add_user_role"
down_revision = "20261126_unique_review_match_result"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "role",
            sa.String(length=50),
            nullable=False,
            server_default="Clinical Reviewer",
        ),
    )
    op.execute("UPDATE users SET role = 'Administrator' WHERE is_admin = true")


def downgrade() -> None:
    op.drop_column("users", "role")

