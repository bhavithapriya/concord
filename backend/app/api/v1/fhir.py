from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import require_roles
from app.models.match_result import MatchResult
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.review_record import ReviewRecord
from app.services.fhir_service import patient_model_to_common

from fhir.patient_transformer import common_patient_to_fhir
from fhir.validator import (
    validate_fhir_resource,
    validate_fhir_bundle,
)

from fhir.hapi_client import execute_transaction_bundle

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
    dependencies=[Depends(require_roles("Administrator", "Interoperability Operator"))],
)


@router.post(
    "/convert/{patient_id}",
    response_model=FhirConversionResponse,
)
def convert_patient_to_fhir(
    patient_id: UUID,
    db: Session = Depends(get_db),
):
    # 1. Retrieve Concord patient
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

    # Protection: check if patient has unresolved identity resolution cases pending human review
    source_records = (
        db.query(PatientSource)
        .filter(
            PatientSource.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    source_ids = [s.source_record_id for s in source_records]
    if source_ids:
        pending_matches = (
            db.query(MatchResult)
            .filter(
                (MatchResult.source_a_record_id.in_(source_ids))
                | (MatchResult.source_b_record_id.in_(source_ids)),
                MatchResult.decision == "REVIEW",
            )
            .all()
        )
        for pm in pending_matches:
            rev = (
                db.query(ReviewRecord)
                .filter(
                    ReviewRecord.match_result_id == pm.match_result_id,
                    ReviewRecord.human_decision.is_not(None),
                )
                .first()
            )
            if not rev:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"Patient {patient_id} has identity resolution cases pending human review. "
                        "Only confirmed canonical identities can be exported to FHIR."
                    ),
                )

    # 2. Retrieve all hospital identifiers
    source_identifiers = [
        {
            "source_system": source.source_system,
            "source_patient_id": source.source_patient_id,
        }
        for source in source_records
    ]

    # 3. Convert database patient into CommonPatient
    common_patient = patient_model_to_common(
        patient,
        db,
    )

    # 4. Generate FHIR resources
    fhir_patient = common_patient_to_fhir(
        common_patient,
        source_identifiers=source_identifiers,
    )

    clinical_resources = [
        *common_patient_to_fhir_encounters(common_patient),
        *common_patient_to_fhir_conditions(common_patient),
        *common_patient_to_fhir_medications(common_patient),
        *common_patient_to_fhir_observations(common_patient),
        *common_patient_to_fhir_procedures(common_patient),
        *common_patient_to_fhir_allergies(common_patient),
    ]

    # 5. Assign canonical Concord Patient reference
    patient_reference = f"Patient/{fhir_patient['id']}"

    for resource in clinical_resources:

        if "subject" in resource:
            resource["subject"]["reference"] = patient_reference

        if "patient" in resource:
            resource["patient"]["reference"] = patient_reference

    # 6. Validate Patient and clinical resources
    all_resources = [
        fhir_patient,
        *clinical_resources,
    ]

    validation_errors = []

    for resource in all_resources:

        is_valid, errors = validate_fhir_resource(resource)

        if not is_valid:
            validation_errors.append({
                "resourceType": resource.get("resourceType"),
                "resourceId": resource.get("id"),
                "errors": errors,
            })

    if validation_errors:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Generated FHIR resources are invalid",
                "errors": validation_errors,
            },
        )

    # 7. Build FHIR transaction Bundle
    transaction_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": resource,
                "request": {
                    "method": "PUT",
                    "url": (
                        f"{resource['resourceType']}/"
                        f"{resource['id']}"
                    ),
                },
            }
            for resource in all_resources
        ],
    }

    # 8. Validate complete transaction Bundle
    is_valid, bundle_errors = validate_fhir_bundle(
        transaction_bundle
    )

    if not is_valid:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "FHIR transaction Bundle is invalid",
                "errors": bundle_errors,
            },
        )

    # 9. Execute one transaction against HAPI FHIR
    try:
        transaction_response = execute_transaction_bundle(
            transaction_bundle
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="FHIR transaction failed in HAPI FHIR",
        )

    # 10. Process transaction response
    response_entries = transaction_response.get(
        "entry",
        [],
    )

    if len(response_entries) != len(all_resources):
        raise HTTPException(
            status_code=502,
            detail="HAPI transaction response entry count mismatch",
        )

    hapi_resources = []

    for resource, response_entry in zip(
        all_resources,
        response_entries,
    ):

        response_info = response_entry.get("response", {})

        status = str(response_info.get("status", ""))

        if not status.startswith(("200", "201", "204")):
            raise HTTPException(
                status_code=502,
                detail="One or more FHIR resources failed in HAPI",
            )

        location = response_info.get("location", "")

        hapi_resource_id = resource["id"]

        if location:
            resource_path = location.split("/_history/")[0]
            hapi_resource_id = resource_path.rstrip("/").split("/")[-1]

        hapi_resources.append({
            "resourceType": resource["resourceType"],
            "concord_resource_id": resource.get("id"),
            "hapi_resource_id": hapi_resource_id,
            "response": response_info,
        })

    # 11. Record audit event and return conversion results
    record_audit_event(
        user="system",
        action="FHIR conversion and export executed",
        resource=f"Patient {patient.concord_patient_id}",
        category="FHIR Interoperability",
        result="Success",
        details={
            "concord_patient_id": str(patient.concord_patient_id),
            "resource_count": len(all_resources),
            "hapi_status": "submitted",
        },
    )

    return {
        "concord_patient_id": patient.concord_patient_id,
        "hapi_patient_id": fhir_patient["id"],
        "resource_count": len(all_resources),
        "resources": all_resources,
        "hapi": {
            "resource_count": len(hapi_resources),
            "resources": hapi_resources,
        },
    }