from app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_procedures(
    patient: CommonPatient,
) -> list[dict]:

    procedures = []
    patient_id = patient.concord_patient_id or patient.source_patient_id

    status_mapping = {
        "preparation": "preparation",
        "in-progress": "in-progress",
        "not-done": "not-done",
        "on-hold": "on-hold",
        "stopped": "stopped",
        "completed": "completed",
        "complete": "completed",
        "finished": "completed",
        "entered-in-error": "entered-in-error",
        "unknown": "unknown",
        "cancelled": "not-done",
        "canceled": "not-done",
    }

    for index, procedure in enumerate(patient.procedures, start=1):

        if not procedure.procedure:
            continue

        fhir_procedure = {
            "resourceType": "Procedure",
            "id": (
                procedure.procedure_id
                or f"{patient_id}-procedure-{index}"
            ),
            "status": status_mapping.get(
                (procedure.status or "").strip().lower(),
                "unknown",
            ),
            "subject": {
                "reference": f"Patient/{patient_id}"
            },
            "code": {
                "text": procedure.procedure,
            },
        }

        if procedure.code:
            fhir_procedure["code"]["coding"] = [
                {
                    "code": procedure.code,
                    "display": procedure.procedure,
                }
            ]

        if procedure.procedure_date:
            fhir_procedure["performedDateTime"] = (
                procedure.procedure_date.isoformat()
            )

        procedures.append(fhir_procedure)

    return procedures