"""enforce unique match_result_id on review_records

Revision ID: 20261126_unique_review_match_result
Revises: 20261120_patient_source_ingestion
Create Date: 2026-11-26

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20261126_unique_review_match_result"
down_revision: Union[str, Sequence[str], None] = "20261120_patient_source_ingestion"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Verify no duplicates exist prior to creating unique constraint
    bind = op.get_bind()
    duplicate_check = bind.execute(
        sa.text(
            """
            SELECT match_result_id, COUNT(*) AS count
            FROM review_records
            GROUP BY match_result_id
            HAVING COUNT(*) > 1
            LIMIT 1;
            """
        )
    ).first()

    if duplicate_check:
        raise RuntimeError(
            f"Cannot create unique constraint: duplicate match_result_id found ({duplicate_check[0]})."
        )

    op.create_unique_constraint(
        "uq_review_records_match_result_id",
        "review_records",
        ["match_result_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_review_records_match_result_id",
        "review_records",
        type_="unique",
    )
