from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.base import Base


class PatientSource(Base):
    __tablename__ = "patient_sources"
    __table_args__ = (
        UniqueConstraint(
            "source_system",
            "source_patient_id",
            name="uq_patient_sources_system_patient",
        ),
    )

    source_record_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    concord_patient_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("concord_patients.concord_patient_id"),
        nullable=False,
    )

    source_system: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    source_patient_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )