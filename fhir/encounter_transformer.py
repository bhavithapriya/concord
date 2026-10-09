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

        fhir_encounter = {
            "resourceType": "Encounter",
            "id": encounter.encounter_id,
            "status": encounter.status or "finished",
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