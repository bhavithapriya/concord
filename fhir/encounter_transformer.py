from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_encounters(
    patient: CommonPatient,
) -> list[dict]:
    """
    Convert Concord encounters into FHIR R4 Encounter resources.
    """

    encounters = []

    for encounter in patient.encounters:

        if not encounter.encounter_id:
            continue

        # Normalize source encounter status to valid FHIR R4 Encounter.status
        source_status = (encounter.status or "").strip().lower()

        status_mapping = {
            "planned": "planned",
            "arrived": "arrived",
            "triaged": "triaged",
            "in progress": "in-progress",
            "in-progress": "in-progress",
            "onleave": "onleave",
            "on leave": "onleave",
            "finished": "finished",
            "completed": "finished",
            "cancelled": "cancelled",
            "canceled": "cancelled",
            "entered in error": "entered-in-error",
            "entered-in-error": "entered-in-error",
            "unknown": "unknown",
        }

        fhir_status = status_mapping.get(source_status, "finished")

        fhir_encounter = {
            "resourceType": "Encounter",
            "id": encounter.encounter_id,
            "status": fhir_status,
            "subject": {
                "reference": (
                    f"Patient/"
                    f"{patient.concord_patient_id or patient.source_patient_id}"
                )
            },
        }

        if encounter.type:
            fhir_encounter["class"] = {
                "code": encounter.type,
                "display": encounter.type,
            }

        if encounter.reason:
            fhir_encounter["reasonCode"] = [
                {
                    "text": encounter.reason
                }
            ]

        if encounter.encounter_date:
            fhir_encounter["period"] = {
                "start": encounter.encounter_date.isoformat()
            }

        encounters.append(fhir_encounter)

    return encounters