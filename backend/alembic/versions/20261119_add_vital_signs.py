"""persist patient vital signs and allow undated encounters

Revision ID: 20261119_vital_signs
Revises: 1f71a0d2cf52
Create Date: 2026-11-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261119_vital_signs"
down_revision: Union[str, Sequence[str], None] = "1f71a0d2cf52"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "vital_signs",
        sa.Column("vital_sign_id", sa.UUID(), nullable=False),
        sa.Column("concord_patient_id", sa.UUID(), nullable=False),
        sa.Column("blood_pressure", sa.String(length=50), nullable=True),
        sa.Column("heart_rate", sa.Float(), nullable=True),
        sa.Column("temperature", sa.Float(), nullable=True),
        sa.Column("respiratory_rate", sa.Float(), nullable=True),
        sa.Column("spo2", sa.Float(), nullable=True),
        sa.Column("weight", sa.Float(), nullable=True),
        sa.Column("weight_unit", sa.String(length=20), nullable=True),
        sa.Column("height", sa.Float(), nullable=True),
        sa.Column("height_unit", sa.String(length=20), nullable=True),
        sa.Column("vital_date", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["concord_patient_id"],
            ["concord_patients.concord_patient_id"],
        ),
        sa.PrimaryKeyConstraint("vital_sign_id"),
    )
    op.alter_column(
        "encounters",
        "encounter_date",
        existing_type=sa.Date(),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "encounters",
        "encounter_date",
        existing_type=sa.Date(),
        nullable=False,
    )
    op.drop_table("vital_signs")
