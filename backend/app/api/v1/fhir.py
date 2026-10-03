from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.patient import ConcordPatient
from backend.app.services.fhir_service import patient_model_to_common

from fhir.patient_transformer import common_patient_to_fhir
from fhir.validator import validate_fhir_resource
from fhir.hapi_client import create_patient


router = APIRouter(
    prefix="/fhir",
    tags=["FHIR"],
)


@router.post("/convert/{patient_id}")
def convert_patient_to_fhir(
    patient_id: UUID,
    db: Session = Depends(get_db),
):
    # 1. Get Concord patient from PostgreSQL
    patient = (
        db.query(ConcordPatient)
        .filter(
            ConcordPatient.concord_patient_id == patient_id
        )
        .first()
    )

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Concord patient not found",
        )

    # 2. Convert DB model → CommonPatient
    common_patient = patient_model_to_common(patient)

    # 3. Convert CommonPatient → FHIR Patient
    fhir_patient = common_patient_to_fhir(common_patient)

    # 4. Validate FHIR resource
    is_valid, errors = validate_fhir_resource(fhir_patient)

    if not is_valid:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Generated FHIR resource is invalid",
                "errors": errors,
            },
        )

    # 5. Send valid FHIR Patient to HAPI FHIR
    try:
        hapi_patient = create_patient(fhir_patient)

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"HAPI FHIR request failed: {str(exc)}",
        )

    # 6. Return result
    return {
        "concord_patient_id": str(patient.concord_patient_id),
        "fhir_resource": fhir_patient,
        "hapi_response": hapi_patient,
    }