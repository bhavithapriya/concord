from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TerminologyMapping(Base):
    """Persistent mapping between a hospital/local code and a standard terminology."""

    __tablename__ = "terminology_mappings"
    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "source_code",
            "domain",
            name="uq_terminology_source_code_domain",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    source_system: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_display: Mapped[str | None] = mapped_column(String(255), nullable=True)
    domain: Mapped[str] = mapped_column(
        String(50), nullable=False, default="Condition", index=True
    )

    target_system: Mapped[str | None] = mapped_column(String(50), nullable=True)
    target_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    target_display: Mapped[str | None] = mapped_column(String(255), nullable=True)

    mapping_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unmapped", index=True
    )
    mapping_method: Mapped[str] = mapped_column(
        String(50), nullable=False, default="manual"
    )
    validation_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unvalidated", index=True
    )
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    history: Mapped[list["TerminologyMappingHistory"]] = relationship(
        back_populates="mapping",
        cascade="all, delete-orphan",
        order_by="TerminologyMappingHistory.changed_at.desc()",
    )


class TerminologyMappingHistory(Base):
    """Audit history of changes to a TerminologyMapping."""

    __tablename__ = "terminology_mapping_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    mapping_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("terminology_mappings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_target_system: Mapped[str | None] = mapped_column(String(50), nullable=True)
    previous_target_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    new_target_system: Mapped[str | None] = mapped_column(String(50), nullable=True)
    new_target_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    validation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[str] = mapped_column(String(255), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    mapping: Mapped[TerminologyMapping] = relationship(back_populates="history")
