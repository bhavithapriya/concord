from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_medications(
    patient: CommonPatient,
) -> list[dict]:
    """
    Convert Concord medications into FHIR R4
    MedicationRequest resources.
    """

    medications = []

    for index, medication in enumerate(
        patient.medications,
        start=1,
    ):

        if not medication.medication:
            continue

        # Normalize source medication status to
        # valid FHIR R4 MedicationRequest.status
        source_status = (
            medication.status or ""
        ).strip().lower()

        status_mapping = {
            "active": "active",
            "on-hold": "on-hold",
            "on hold": "on-hold",
            "cancelled": "cancelled",
            "canceled": "cancelled",
            "completed": "completed",
            "stopped": "stopped",
            "draft": "draft",
            "entered-in-error": "entered-in-error",
            "entered in error": "entered-in-error",
            "unknown": "unknown",
        }

        fhir_status = status_mapping.get(
            source_status,
            "active",
        )

        fhir_medication = {
            "resourceType": "MedicationRequest",
            "id": (
                f"{patient.concord_patient_id}"
                f"-medication-{index}"
            ),
            "status": fhir_status,
            "intent": "order",
            "subject": {
                "reference": (
                    f"Patient/"
                    f"{patient.concord_patient_id or patient.source_patient_id}"
                )
            },
            "medicationCodeableConcept": {
                "text": medication.medication
            },
        }

        if medication.code:
            fhir_medication[
                "medicationCodeableConcept"
            ]["coding"] = [
                {
                    "code": medication.code,
                    "display": medication.medication,
                }
            ]

        dosage_parts = []

        if medication.dose:
            dosage_parts.append(
                f"Dose: {medication.dose}"
            )

        if medication.unit:
            dosage_parts.append(
                f"Unit: {medication.unit}"
            )

        if medication.route:
            dosage_parts.append(
                f"Route: {medication.route}"
            )

        if medication.frequency:
            dosage_parts.append(
                f"Frequency: {medication.frequency}"
            )

        if dosage_parts:
            fhir_medication["dosageInstruction"] = [
                {
                    "text": ", ".join(dosage_parts)
                }
            ]

        medications.append(fhir_medication)

    return medications