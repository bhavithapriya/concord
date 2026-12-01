"""Add hospital_registry table.

Revision ID: 20261130_add_hospital_registry
Revises: 20261130_add_terminology_mappings
Create Date: 2026-11-30
"""

from alembic import op
import sqlalchemy as sa


revision = "20261130_add_hospital_registry"
down_revision = "20261130_add_terminology_mappings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "hospital_registry",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("source_system", sa.String(length=100), nullable=False),
        sa.Column("endpoint_url", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("last_successful_exchange", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_failed_exchange", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("updated_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        sa.UniqueConstraint("source_system"),
    )
    op.create_index("ix_hospital_registry_name", "hospital_registry", ["name"])
    op.create_index(
        "ix_hospital_registry_source_system",
        "hospital_registry",
        ["source_system"],
    )
    op.create_index("ix_hospital_registry_status", "hospital_registry", ["status"])


def downgrade() -> None:
    op.drop_index("ix_hospital_registry_status", table_name="hospital_registry")
    op.drop_index("ix_hospital_registry_source_system", table_name="hospital_registry")
    op.drop_index("ix_hospital_registry_name", table_name="hospital_registry")
    op.drop_table("hospital_registry")
