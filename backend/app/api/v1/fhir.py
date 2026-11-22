from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.patient import ConcordPatient
from app.services.fhir_service import patient_model_to_common

from fhir.patient_transformer import common_patient_to_fhir
from fhir.validator import validate_fhir_resource
from fhir.hapi_client import create_resource

from fhir.encounter_transformer import common_patient_to_fhir_encounters
from fhir.condition_transformer import common_patient_to_fhir_conditions
from fhir.medication_transformer import common_patient_to_fhir_medications
from fhir.observation_transformer import common_patient_to_fhir_observations
from fhir.procedure_transformer import common_patient_to_fhir_procedures
from fhir.allergy_transformer import common_patient_to_fhir_allergies

from app.schemas.fhir import FhirConversionResponse


router = APIRouter(
    prefix="/fhir",
    tags=["FHIR"],
    dependencies=[Depends(get_current_active_user)],
)


@router.post(
    "/convert/{patient_id}",
    response_model=FhirConversionResponse,
)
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
    common_patient = patient_model_to_common(
        patient,
        db,
    )

    # 3. Convert CommonPatient → FHIR resources
    fhir_patient = common_patient_to_fhir(common_patient)

    fhir_encounters = common_patient_to_fhir_encounters(
        common_patient
    )

    fhir_conditions = common_patient_to_fhir_conditions(
        common_patient
    )

    fhir_medications = common_patient_to_fhir_medications(
        common_patient
    )

    fhir_observations = common_patient_to_fhir_observations(
        common_patient
    )

    fhir_procedures = common_patient_to_fhir_procedures(
        common_patient
    )

    fhir_allergies = common_patient_to_fhir_allergies(
        common_patient
    )

    # 4. Patient must be sent first because
    # all clinical resources reference this Patient.
    try:
        hapi_patient = create_resource(
            "Patient",
            fhir_patient,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Failed to create Patient in HAPI FHIR",
                "error": str(exc),
            },
        )

    # HAPI may assign its own resource ID.
    hapi_patient_id = hapi_patient.get("id")

    if not hapi_patient_id:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "HAPI FHIR did not return a Patient resource ID"
            },
        )

    # 5. Update all clinical-resource references
    # to point to the Patient actually created in HAPI.
    patient_reference = f"Patient/{hapi_patient_id}"

    for resource in (
        fhir_encounters
        + fhir_conditions
        + fhir_medications
        + fhir_observations
        + fhir_procedures
        + fhir_allergies
    ):
        if "subject" in resource:
            resource["subject"]["reference"] = patient_reference

        if "patient" in resource:
            resource["patient"]["reference"] = patient_reference

    # 6. Combine remaining FHIR resources
    clinical_resources = [
        *fhir_encounters,
        *fhir_conditions,
        *fhir_medications,
        *fhir_observations,
        *fhir_procedures,
        *fhir_allergies,
    ]

    # 7. Validate clinical resources
    validation_errors = []

    for resource in clinical_resources:
        is_valid, errors = validate_fhir_resource(resource)

        if not is_valid:
            validation_errors.append(
                {
                    "resourceType": resource.get(
                        "resourceType"
                    ),
                    "resourceId": resource.get("id"),
                    "errors": errors,
                }
            )

    if validation_errors:
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "One or more generated FHIR "
                    "resources are invalid"
                ),
                "errors": validation_errors,
            },
        )

    # 8. Send clinical resources to HAPI
    hapi_resources = [
        {
            "resourceType": "Patient",
            "concord_resource_id": fhir_patient.get("id"),
            "hapi_resource_id": hapi_patient_id,
            "response": hapi_patient,
        }
    ]

    try:
        for resource in clinical_resources:
            resource_type = resource["resourceType"]

            hapi_response = create_resource(
                resource_type,
                resource,
            )

            hapi_resources.append(
                {
                    "resourceType": resource_type,
                    "concord_resource_id": resource.get("id"),
                    "hapi_resource_id": hapi_response.get("id"),
                    "response": hapi_response,
                }
            )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": (
                    "Failed to send FHIR resource "
                    "to HAPI FHIR"
                ),
                "error": str(exc),
            },
        )

    # 9. Return conversion + HAPI results
    return {
        "concord_patient_id": str(
            patient.concord_patient_id
        ),
        "hapi_patient_id": hapi_patient_id,
        "resource_count": 1 + len(clinical_resources),
        "resources": [
            fhir_patient,
            *clinical_resources,
        ],
        "hapi": {
            "resource_count": len(hapi_resources),
            "resources": hapi_resources,
        },
    }