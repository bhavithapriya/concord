"""Add token_version column to users table for JWT revocation.

Revision ID: 20261130_add_user_token_version
Revises: 20261130_add_hospital_registry
Create Date: 2026-11-30
"""

from alembic import op
import sqlalchemy as sa


revision = "20261130_add_user_token_version"
down_revision = "20261130_add_hospital_registry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            nullable=False,
            server_default="1",
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "token_version")
