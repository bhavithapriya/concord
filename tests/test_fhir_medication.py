from datetime import date

from backend.app.schemas.common_patient import (
    CommonPatient,
    Medication,
)
from fhir.medication_transformer import (
    common_patient_to_fhir_medications,
)


def test_common_patient_to_fhir_medications():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-005",
        concord_patient_id="concord-test-005",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        medications=[
            Medication(
                medication="Metformin",
                code="860975",
                dose="500",
                unit="mg",
                route="oral",
                frequency="twice daily",
                status="active",
            )
        ],
    )

    result = common_patient_to_fhir_medications(patient)

    assert len(result) == 1

    medication = result[0]

    assert medication["resourceType"] == "MedicationRequest"
    assert medication["id"] == "concord-test-005-medication-1"
    assert medication["status"] == "active"
    assert medication["intent"] == "order"

    assert medication["subject"]["reference"] == (
        "Patient/concord-test-005"
    )

    assert (
        medication["medicationCodeableConcept"]["text"]
        == "Metformin"
    )

    assert (
        medication["medicationCodeableConcept"]["coding"][0]["code"]
        == "860975"
    )

    assert (
        medication["medicationCodeableConcept"]["coding"][0]["display"]
        == "Metformin"
    )

    assert medication["dosageInstruction"][0]["text"] == (
        "Dose: 500, Unit: mg, Route: oral, Frequency: twice daily"
    )