from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_procedures(
    patient: CommonPatient,
) -> list[dict]:

    procedures = []

    for index, procedure in enumerate(patient.procedures, start=1):

        if not procedure.procedure:
            continue

        fhir_procedure = {
            "resourceType": "Procedure",
            "id": f"{patient.concord_patient_id}-procedure-{index}",
            "status": procedure.status or "completed",
            "subject": {
                "reference": (
                    f"Patient/"
                    f"{patient.concord_patient_id or patient.source_patient_id}"
                )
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