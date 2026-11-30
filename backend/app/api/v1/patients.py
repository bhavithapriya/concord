from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.masking import mask_patient_dict
from app.core.reveal import (
    get_reveal_status,
    grant_reveal,
    is_reveal_active,
    revoke_reveal,
)
from app.core.security import (
    get_current_active_user,
    get_current_admin_user,
    require_roles,
)
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.user import User
from app.schemas.patient import (
    PatientCreate,
    PatientResponse,
    PatientSourceResponse,
    PatientUpdate,
    RevealHideRequest,
    RevealRequest,
    RevealResponse,
    RevealStatusResponse,
)

router = APIRouter(
    prefix="/patients",
    tags=["Patients"],
    dependencies=[Depends(get_current_active_user)],
)


def _format_patient_response(patient: ConcordPatient, is_unmasked: bool) -> PatientResponse:
    """Format ConcordPatient into PatientResponse, applying PII masking if not unmasked."""
    data = {
        "concord_patient_id": patient.concord_patient_id,
        "first_name": patient.first_name,
        "last_name": patient.last_name,
        "middle_name": patient.middle_name,
        "date_of_birth": patient.date_of_birth,
        "gender": patient.gender,
        "phone": patient.phone,
        "email": patient.email,
        "address": patient.address,
        "postal_code": patient.postal_code,
        "marital_status": patient.marital_status,
        "is_masked": not is_unmasked,
    }
    if not is_unmasked:
        data = mask_patient_dict(data)
        data["is_masked"] = True
    return PatientResponse(**data)


# ---------------------------------------------------------------------------
# Patient-Specific Temporary Reveal Endpoints (Step 3 / Task 13 Phase 3A)
# ---------------------------------------------------------------------------

@router.post("/reveal", response_model=RevealResponse)
def request_patient_reveal(
    request: RevealRequest,
    current_user: User = Depends(
        require_roles(
            "Administrator",
            "Clinical Reviewer",
            "Interoperability Operator",
        )
    ),
):
    """Request a temporary time-limited reveal grant for a specific patient with justification."""
    try:
        grant = grant_reveal(
            user_id=str(current_user.id),
            user_email=current_user.email,
            patient_id=str(request.patient_id),
            reason=request.reason,
            duration_minutes=request.duration_minutes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    record_audit_event(
        user=current_user.email,
        action="Patient data revealed",
        resource=f"Patient {request.patient_id}",
        category="Access",
        result="Success",
        details={
            "patient_id": str(request.patient_id),
            "reason": request.reason,
            "duration_minutes": grant["duration_minutes"],
            "expires_at": grant["expires_at"],
        },
    )

    return RevealResponse(**grant)


@router.post("/reveal/hide")
@router.post("/hide")
def hide_patient_reveal(
    request: RevealHideRequest | None = None,
    patient_id: UUID | None = Query(default=None, description="Optional patient UUID to revoke"),
    current_user: User = Depends(
        require_roles(
            "Administrator",
            "Clinical Reviewer",
            "Interoperability Operator",
        )
    ),
):
    """Immediately revoke active temporary reveal grant for a patient (or all user grants)."""
    target_patient_id = (request.patient_id if request and request.patient_id else None) or patient_id
    was_active = revoke_reveal(
        user_id=str(current_user.id),
        patient_id=str(target_patient_id) if target_patient_id else None,
    )

    resource_name = f"Patient {target_patient_id}" if target_patient_id else "patients"
    record_audit_event(
        user=current_user.email,
        action="Patient data hidden",
        resource=resource_name,
        category="Access",
        result="Success",
        details={
            "patient_id": str(target_patient_id) if target_patient_id else "all",
            "was_active": was_active,
        },
    )

    return {
        "status": "hidden",
        "revealed": False,
        "patient_id": str(target_patient_id) if target_patient_id else None,
    }


@router.get("/reveal/status", response_model=RevealStatusResponse)
def check_patient_reveal_status(
    patient_id: UUID | None = Query(default=None, description="Patient UUID to check status for"),
    current_user: User = Depends(
        require_roles(
            "Administrator",
            "Clinical Reviewer",
            "Interoperability Operator",
        )
    ),
):
    """Check current reveal grant status and remaining time for a specific patient."""
    status_info = get_reveal_status(
        user_id=str(current_user.id),
        patient_id=str(patient_id) if patient_id else None,
    )
    return RevealStatusResponse(**status_info)


# ---------------------------------------------------------------------------
# Patient CRUD Endpoints (Masked by default & Paginated)
# ---------------------------------------------------------------------------

@router.post("/", response_model=PatientResponse)
def create_patient(
    patient: PatientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("Administrator", "Clinical Reviewer")
    ),
):
    """Create a new patient record."""
    db_patient = ConcordPatient(**patient.model_dump())

    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)

    record_audit_event(
        user=current_user.email,
        action="Patient created",
        resource=f"Patient {db_patient.concord_patient_id}",
        category="Record change",
        result="Success",
    )

    unmasked = is_reveal_active(str(current_user.id), str(db_patient.concord_patient_id))
    return _format_patient_response(db_patient, is_unmasked=unmasked)


@router.get("/", response_model=list[PatientResponse])
def get_patients(
    limit: int = Query(default=50, ge=1, le=100, description="Page size limit (1-100)"),
    offset: int = Query(default=0, ge=0, description="Page offset (>= 0)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve patient records with pagination.
    
    PII is always masked in the list view to prevent bulk data harvesting.
    """
    patients = (
        db.query(ConcordPatient)
        .order_by(ConcordPatient.concord_patient_id)
        .offset(offset)
        .limit(limit)
        .all()
    )

    record_audit_event(
        user=current_user.email,
        action="Accessed patient list",
        resource="patients",
        category="Access",
        result="Success",
        details={
            "count": len(patients),
            "limit": limit,
            "offset": offset,
            "revealed": False,
        },
    )

    return [_format_patient_response(p, is_unmasked=False) for p in patients]


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve single patient record.
    
    PII is unmasked ONLY if an active, non-expired reveal grant exists for BOTH
    the authenticated user AND this specific patient.
    """
    patient = db.get(ConcordPatient, patient_id)

    if not patient:
        record_audit_event(
            user=current_user.email,
            action="Viewed patient details",
            resource=f"Patient {patient_id}",
            category="Access",
            result="Failed",
            details={"error": "Not found"},
        )
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    unmasked = is_reveal_active(str(current_user.id), str(patient_id))

    record_audit_event(
        user=current_user.email,
        action="Viewed patient details",
        resource=f"Patient {patient_id}",
        category="Access",
        result="Success",
        details={"patient_id": str(patient_id), "revealed": unmasked},
    )

    return _format_patient_response(patient, is_unmasked=unmasked)


@router.put("/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: UUID,
    patient_data: PatientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("Administrator", "Clinical Reviewer")
    ),
):
    """Update patient details."""
    patient = db.get(ConcordPatient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    update_data = patient_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)

    record_audit_event(
        user=current_user.email,
        action="Patient updated",
        resource=f"Patient {patient_id}",
        category="Record change",
        result="Success",
    )

    unmasked = is_reveal_active(str(current_user.id), str(patient_id))
    return _format_patient_response(patient, is_unmasked=unmasked)


@router.delete("/{patient_id}")
def delete_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_current_admin_user),
):
    """Admin-only: Delete patient record. Ordinary reviewers are rejected with HTTP 403."""
    patient = db.get(ConcordPatient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    db.delete(patient)
    db.commit()

    record_audit_event(
        user=admin_user.email,
        action="Patient deleted",
        resource=f"Patient {patient_id}",
        category="Record change",
        result="Success",
    )

    return {"message": "Patient deleted successfully"}


@router.get("/sources/list", response_model=list[PatientSourceResponse])
def get_patient_sources(
    source_system: str | None = Query(default=None, description="Filter by source system (e.g. Hospital A, Hospital B)"),
    limit: int = Query(default=50, ge=1, le=100, description="Page size limit"),
    offset: int = Query(default=0, ge=0, description="Page offset"),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(
            "Administrator",
            "Clinical Reviewer",
            "Interoperability Operator",
        )
    ),
):
    """Retrieve ingested Hospital A and Hospital B source identity records."""
    query = db.query(PatientSource)
    if source_system:
        norm_sys = source_system.strip().lower().replace("_", " ").replace("-", " ")
        all_sources = query.all()
        filtered = [
            s for s in all_sources
            if s.source_system.strip().lower().replace("_", " ").replace("-", " ") == norm_sys
        ]
        return filtered[offset : offset + limit]

    sources = (
        query
        .order_by(PatientSource.source_system, PatientSource.source_patient_id)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return sources

