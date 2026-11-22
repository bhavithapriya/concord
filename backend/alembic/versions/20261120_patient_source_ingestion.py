"""support source ingestion and missing patient birth dates

Revision ID: 20261120_patient_source_ingestion
Revises: 20261119_vital_signs
Create Date: 2026-11-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261120_patient_source_ingestion"
down_revision: Union[str, Sequence[str], None] = (
    "20261119_vital_signs",
    "a1b2c3d4e5f6",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "concord_patients",
        "date_of_birth",
        existing_type=sa.Date(),
        nullable=True,
    )

def downgrade() -> None:
    bind = op.get_bind()
    null_birth_date = bind.execute(
        sa.text(
            "SELECT 1 FROM concord_patients "
            "WHERE date_of_birth IS NULL LIMIT 1"
        )
    ).first()
    if null_birth_date:
        raise RuntimeError(
            "Cannot make date_of_birth non-null while patients have unknown "
            "birth dates."
        )
    op.alter_column(
        "concord_patients",
        "date_of_birth",
        existing_type=sa.Date(),
        nullable=False,
    )
