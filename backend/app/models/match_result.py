from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.base import Base


class MatchResult(Base):
    __tablename__ = "match_results"

    match_result_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    source_a_record_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("patient_sources.source_record_id"),
        nullable=False,
    )

    source_b_record_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("patient_sources.source_record_id"),
        nullable=False,
    )

    decision: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    matched_fields: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    conflicting_fields: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    terminology_mappings: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )