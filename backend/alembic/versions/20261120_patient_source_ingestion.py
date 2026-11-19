"""support source ingestion and missing patient birth dates

Revision ID: 20261120_patient_source_ingestion
Revises: 20261119_vital_signs
Create Date: 2026-11-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261120_patient_source_ingestion"
down_revision: Union[str, Sequence[str], None] = "20261119_vital_signs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "concord_patients",
        "date_of_birth",
        existing_type=sa.Date(),
        nullable=True,
    )
    op.create_unique_constraint(
        "uq_patient_sources_system_patient",
        "patient_sources",
        ["source_system", "source_patient_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_patient_sources_system_patient",
        "patient_sources",
        type_="unique",
    )
    op.alter_column(
        "concord_patients",
        "date_of_birth",
        existing_type=sa.Date(),
        nullable=False,
    )
