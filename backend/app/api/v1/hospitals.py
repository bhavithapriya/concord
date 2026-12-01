from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import require_roles
from app.models.hospital import HospitalRegistry
from app.models.patient_source import PatientSource
from app.models.user import User

router = APIRouter(prefix="/hospitals", tags=["Hospitals"])

READ_ROLES = require_roles(
    "Administrator", "Clinical Reviewer", "Interoperability Operator", "Auditor"
)
WRITE_ROLES = require_roles("Administrator", "Interoperability Operator")

HospitalStatus = Literal["Registered", "Connected", "Disconnected", "Error"]


class HospitalCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    source_system: str = Field(..., min_length=1, max_length=100)
    endpoint_url: str | None = Field(default=None, max_length=255)
    status: HospitalStatus = "Registered"


class HospitalUpdate(BaseModel):
    endpoint_url: str | None = Field(default=None, max_length=255)
    status: HospitalStatus | None = None
    last_successful_exchange: datetime | None = None
    last_failed_exchange: datetime | None = None
    last_error: str | None = None


class HospitalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    source_system: str
    endpoint_url: str | None
    status: str
    last_successful_exchange: datetime | None
    last_failed_exchange: datetime | None
    last_error: str | None
    ingested_records_count: int = 0
    created_by: str
    updated_by: str
    created_at: datetime
    updated_at: datetime


@router.get("/", response_model=list[HospitalResponse])
def list_hospitals(
    db: Session = Depends(get_db),
    current_user: User = Depends(READ_ROLES),
):
    hospitals = list(
        db.scalars(select(HospitalRegistry).order_by(HospitalRegistry.name.asc())).all()
    )
    raw_counts = db.execute(
        select(
            PatientSource.source_system,
            func.count(PatientSource.source_record_id),
        ).group_by(PatientSource.source_system)
    ).all()
    counts: dict[str, int] = {}
    for src, cnt in raw_counts:
        if src:
            key = src.strip().casefold()
            counts[key] = counts.get(key, 0) + int(cnt)
    results: list[HospitalResponse] = []
    for h in hospitals:
        item = HospitalResponse.model_validate(h)
        item.ingested_records_count = counts.get(h.source_system.strip().casefold(), 0)
        results.append(item)
    return results


@router.post("/", response_model=HospitalResponse, status_code=status.HTTP_201_CREATED)
def register_hospital(
    payload: HospitalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(WRITE_ROLES),
):
    existing = db.scalar(
        select(HospitalRegistry).where(
            (HospitalRegistry.name == payload.name)
            | (HospitalRegistry.source_system == payload.source_system)
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Hospital with this name or source_system is already registered",
        )

    hospital = HospitalRegistry(
        name=payload.name.strip(),
        source_system=payload.source_system.strip(),
        endpoint_url=payload.endpoint_url,
        status=payload.status,
        created_by=current_user.email,
        updated_by=current_user.email,
    )
    db.add(hospital)
    db.commit()
    db.refresh(hospital)

    record_audit_event(
        user=current_user.email,
        action="HOSPITAL_REGISTERED",
        resource=f"hospital:{hospital.id}",
        result="SUCCESS",
        category="hospitals",
        details={"name": hospital.name, "source_system": hospital.source_system, "status": hospital.status},
    )
    return HospitalResponse.model_validate(hospital)


@router.patch("/{hospital_id}", response_model=HospitalResponse)
def update_hospital(
    hospital_id: str,
    payload: HospitalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(WRITE_ROLES),
):
    hospital = db.get(HospitalRegistry, hospital_id)
    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hospital not found",
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(hospital, field, value)
    hospital.updated_by = current_user.email

    db.commit()
    db.refresh(hospital)

    record_audit_event(
        user=current_user.email,
        action="HOSPITAL_UPDATED",
        resource=f"hospital:{hospital.id}",
        result="SUCCESS",
        category="hospitals",
        details={"status": hospital.status},
    )
    return HospitalResponse.model_validate(hospital)
