from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.security import require_roles
from app.core.database import get_db
from app.models.terminology import TerminologyMapping, TerminologyMappingHistory
from app.models.user import User
from app.schemas.terminology import (
    TerminologyMappingCreate,
    TerminologyMappingHistoryResponse,
    TerminologyMappingResponse,
    TerminologyMappingUpdate,
    TerminologyValidationRequest,
    UnmappedCodeItem,
)
from app.services.terminology_service import (
    evaluate_validation_status,
    identify_unmapped_codes,
    record_mapping_history,
)

router = APIRouter(prefix="/terminology", tags=["Terminology"])

READ_ROLES = require_roles(
    "Administrator", "Clinical Reviewer", "Interoperability Operator", "Auditor"
)
WRITE_ROLES = require_roles(
    "Administrator", "Clinical Reviewer", "Interoperability Operator"
)


@router.get("/", response_model=list[TerminologyMappingResponse])
def list_mappings(
    domain: str | None = Query(default=None),
    mapping_status: str | None = Query(default=None),
    validation_status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(READ_ROLES),
):
    stmt = select(TerminologyMapping)
    if domain:
        stmt = stmt.where(TerminologyMapping.domain == domain)
    if mapping_status:
        stmt = stmt.where(TerminologyMapping.mapping_status == mapping_status)
    if validation_status:
        stmt = stmt.where(TerminologyMapping.validation_status == validation_status)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                TerminologyMapping.source_code.ilike(pattern),
                TerminologyMapping.source_display.ilike(pattern),
                TerminologyMapping.target_code.ilike(pattern),
                TerminologyMapping.target_display.ilike(pattern),
            )
        )
    stmt = stmt.order_by(TerminologyMapping.updated_at.desc()).offset(offset).limit(limit)
    return list(db.scalars(stmt).all())


@router.get("/unmapped", response_model=list[UnmappedCodeItem])
def list_unmapped_codes(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(READ_ROLES),
):
    return identify_unmapped_codes(db, limit=limit)


@router.get("/{mapping_id}", response_model=TerminologyMappingResponse)
def get_mapping(
    mapping_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(READ_ROLES),
):
    mapping = db.get(TerminologyMapping, mapping_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terminology mapping not found",
        )
    return mapping


@router.get(
    "/{mapping_id}/history",
    response_model=list[TerminologyMappingHistoryResponse],
)
def get_mapping_history(
    mapping_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(READ_ROLES),
):
    mapping = db.get(TerminologyMapping, mapping_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terminology mapping not found",
        )
    stmt = (
        select(TerminologyMappingHistory)
        .where(TerminologyMappingHistory.mapping_id == mapping_id)
        .order_by(TerminologyMappingHistory.changed_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post(
    "/",
    response_model=TerminologyMappingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_mapping(
    payload: TerminologyMappingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(WRITE_ROLES),
):
    existing = db.scalar(
        select(TerminologyMapping).where(
            TerminologyMapping.source_system == payload.source_system,
            TerminologyMapping.source_code == payload.source_code,
            TerminologyMapping.domain == payload.domain,
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Mapping already exists for this source_system, source_code, and domain",
        )

    validation_status = evaluate_validation_status(
        mapping_status=payload.mapping_status,
        target_system=payload.target_system,
        target_code=payload.target_code,
    )
    mapping = TerminologyMapping(
        source_system=payload.source_system,
        source_code=payload.source_code,
        source_display=payload.source_display,
        domain=payload.domain,
        target_system=payload.target_system,
        target_code=payload.target_code,
        target_display=payload.target_display,
        mapping_status=payload.mapping_status,
        mapping_method=payload.mapping_method,
        validation_status=validation_status,
        confidence=payload.confidence,
        notes=payload.notes,
        created_by=current_user.email,
        updated_by=current_user.email,
    )
    db.add(mapping)
    db.flush()

    record_mapping_history(
        db,
        mapping=mapping,
        action="created",
        previous_status=None,
        previous_target_system=None,
        previous_target_code=None,
        changed_by=current_user.email,
        notes=payload.notes,
    )
    db.commit()
    db.refresh(mapping)

    record_audit_event(
        user=current_user.email,
        action="TERMINOLOGY_MAPPING_CREATED",
        resource=f"terminology:{mapping.id}",
        result="SUCCESS",
        category="terminology",
        details={
            "source_system": mapping.source_system,
            "source_code": mapping.source_code,
            "target_system": mapping.target_system,
            "target_code": mapping.target_code,
            "validation_status": mapping.validation_status,
        },
    )
    return mapping


@router.patch("/{mapping_id}", response_model=TerminologyMappingResponse)
def update_mapping(
    mapping_id: str,
    payload: TerminologyMappingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(WRITE_ROLES),
):
    mapping = db.get(TerminologyMapping, mapping_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terminology mapping not found",
        )

    prev_status = mapping.mapping_status
    prev_target_sys = mapping.target_system
    prev_target_code = mapping.target_code

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(mapping, field, value)

    mapping.validation_status = evaluate_validation_status(
        mapping_status=mapping.mapping_status,
        target_system=mapping.target_system,
        target_code=mapping.target_code,
    )
    mapping.updated_by = current_user.email

    action = payload.mapping_status if payload.mapping_status else "updated"
    record_mapping_history(
        db,
        mapping=mapping,
        action=action,
        previous_status=prev_status,
        previous_target_system=prev_target_sys,
        previous_target_code=prev_target_code,
        changed_by=current_user.email,
        notes=payload.notes,
    )
    db.commit()
    db.refresh(mapping)

    record_audit_event(
        user=current_user.email,
        action="TERMINOLOGY_MAPPING_UPDATED",
        resource=f"terminology:{mapping.id}",
        result="SUCCESS",
        category="terminology",
        details={
            "previous_status": prev_status,
            "new_status": mapping.mapping_status,
            "validation_status": mapping.validation_status,
        },
    )
    return mapping


@router.post("/{mapping_id}/validate", response_model=TerminologyMappingResponse)
def validate_mapping(
    mapping_id: str,
    payload: TerminologyValidationRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(WRITE_ROLES),
):
    mapping = db.get(TerminologyMapping, mapping_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Terminology mapping not found",
        )

    prev_status = mapping.mapping_status
    mapping.validation_status = evaluate_validation_status(
        mapping_status=mapping.mapping_status,
        target_system=mapping.target_system,
        target_code=mapping.target_code,
    )
    mapping.updated_by = current_user.email

    record_mapping_history(
        db,
        mapping=mapping,
        action="validated",
        previous_status=prev_status,
        previous_target_system=mapping.target_system,
        previous_target_code=mapping.target_code,
        changed_by=current_user.email,
        notes=payload.notes if payload else None,
    )
    db.commit()
    db.refresh(mapping)

    record_audit_event(
        user=current_user.email,
        action="TERMINOLOGY_MAPPING_VALIDATED",
        resource=f"terminology:{mapping.id}",
        result="SUCCESS",
        category="terminology",
        details={"validation_status": mapping.validation_status},
    )
    return mapping
