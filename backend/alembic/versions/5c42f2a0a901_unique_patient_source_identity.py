"""prevent duplicate hospital source identity mappings

Revision ID: 5c42f2a0a901
Revises: 1f71a0d2cf52
Create Date: 2026-11-09

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5c42f2a0a901"
down_revision: Union[str, Sequence[str], None] = "1f71a0d2cf52"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    duplicate = bind.execute(
        sa.text(
            "SELECT 1 FROM patient_sources "
            "GROUP BY source_system, source_patient_id "
            "HAVING COUNT(*) > 1 LIMIT 1"
        )
    ).first()
    if duplicate:
        raise RuntimeError(
            "Duplicate patient source mappings exist; resolve them before "
            "applying this migration."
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
