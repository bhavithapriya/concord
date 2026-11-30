from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class ReviewRecord(Base):
    __tablename__ = "review_records"
    __table_args__ = (
        UniqueConstraint(
            "match_result_id",
            name="uq_review_records_match_result_id",
        ),
    )

    review_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    match_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("match_results.match_result_id"),
        nullable=False,
    )

    ai_decision: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    human_decision: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    correction: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    final_decision: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    reviewer: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
    