"""Add terminology_mappings and terminology_mapping_history tables.

Revision ID: 20261130_add_terminology_mappings
Revises: 20261126_add_user_role
Create Date: 2026-11-30
"""

from alembic import op
import sqlalchemy as sa


revision = "20261130_add_terminology_mappings"
down_revision = "20261126_add_user_role"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "terminology_mappings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_system", sa.String(length=100), nullable=False),
        sa.Column("source_code", sa.String(length=100), nullable=False),
        sa.Column("source_display", sa.String(length=255), nullable=True),
        sa.Column("domain", sa.String(length=50), nullable=False),
        sa.Column("target_system", sa.String(length=50), nullable=True),
        sa.Column("target_code", sa.String(length=100), nullable=True),
        sa.Column("target_display", sa.String(length=255), nullable=True),
        sa.Column("mapping_status", sa.String(length=32), nullable=False),
        sa.Column("mapping_method", sa.String(length=50), nullable=False),
        sa.Column("validation_status", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("updated_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_system",
            "source_code",
            "domain",
            name="uq_terminology_source_code_domain",
        ),
    )
    op.create_index(
        "ix_terminology_mappings_source_system",
        "terminology_mappings",
        ["source_system"],
    )
    op.create_index(
        "ix_terminology_mappings_source_code",
        "terminology_mappings",
        ["source_code"],
    )
    op.create_index(
        "ix_terminology_mappings_domain",
        "terminology_mappings",
        ["domain"],
    )
    op.create_index(
        "ix_terminology_mappings_mapping_status",
        "terminology_mappings",
        ["mapping_status"],
    )
    op.create_index(
        "ix_terminology_mappings_validation_status",
        "terminology_mappings",
        ["validation_status"],
    )

    op.create_table(
        "terminology_mapping_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("mapping_id", sa.String(length=36), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("previous_target_system", sa.String(length=50), nullable=True),
        sa.Column("previous_target_code", sa.String(length=100), nullable=True),
        sa.Column("new_target_system", sa.String(length=50), nullable=True),
        sa.Column("new_target_code", sa.String(length=100), nullable=True),
        sa.Column("validation_status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("changed_by", sa.String(length=255), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["mapping_id"],
            ["terminology_mappings.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_terminology_mapping_history_mapping_id",
        "terminology_mapping_history",
        ["mapping_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_terminology_mapping_history_mapping_id",
        table_name="terminology_mapping_history",
    )
    op.drop_table("terminology_mapping_history")
    op.drop_index(
        "ix_terminology_mappings_validation_status",
        table_name="terminology_mappings",
    )
    op.drop_index(
        "ix_terminology_mappings_mapping_status",
        table_name="terminology_mappings",
    )
    op.drop_index(
        "ix_terminology_mappings_domain",
        table_name="terminology_mappings",
    )
    op.drop_index(
        "ix_terminology_mappings_source_code",
        table_name="terminology_mappings",
    )
    op.drop_index(
        "ix_terminology_mappings_source_system",
        table_name="terminology_mappings",
    )
    op.drop_table("terminology_mappings")
