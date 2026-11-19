from datetime import date
import pytest

from backend.app.schemas.common_patient import (
    CommonPatient,
    Medication,
)
from fhir.medication_transformer import (
    common_patient_to_fhir_medications,
)
from fhir.hapi_client import create_patient, create_resource

pytestmark = pytest.mark.integration


def test_create_medication_request_in_hapi():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-008",
        concord_patient_id="concord-test-008",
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

    # Convert CommonPatient → FHIR MedicationRequest
    medications = common_patient_to_fhir_medications(patient)

    assert len(medications) == 1

    medication_request = medications[0]

    # Create Patient in HAPI first
    fhir_patient = {
        "resourceType": "Patient",
        "id": "concord-test-008",
        "name": [
            {
                "family": "Sharma",
                "given": ["Priya"],
            }
        ],
        "gender": "female",
        "birthDate": "2002-06-14",
    }

    created_patient = create_patient(fhir_patient)

    assert created_patient["resourceType"] == "Patient"

    # HAPI assigns its own Patient ID
    hapi_patient_id = created_patient["id"]

    # Use the actual HAPI Patient ID
    medication_request["subject"]["reference"] = (
        f"Patient/{hapi_patient_id}"
    )

    # Create MedicationRequest in HAPI
    result = create_resource(
        "MedicationRequest",
        medication_request,
    )

    assert result["resourceType"] == "MedicationRequest"
    assert result["id"]

    assert result["subject"]["reference"] == (
        f"Patient/{hapi_patient_id}"
    )

    assert result["status"] == "active"
    assert result["intent"] == "order"