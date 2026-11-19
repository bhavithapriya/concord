from datetime import date
import pytest

from backend.app.schemas.common_patient import (
    CommonPatient,
    Condition,
)
from fhir.condition_transformer import (
    common_patient_to_fhir_conditions,
)
from fhir.hapi_client import create_patient, create_resource

pytestmark = pytest.mark.integration


def test_create_condition_in_hapi():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-006",
        concord_patient_id="concord-test-006",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        conditions=[
            Condition(
                diagnosis="Type 2 Diabetes Mellitus",
                code="E11",
                description="Type 2 diabetes mellitus",
                status="active",
                onset_date=date(2024, 1, 10),
            )
        ],
    )

    # Convert CommonPatient → FHIR Condition
    conditions = common_patient_to_fhir_conditions(patient)

    assert len(conditions) == 1

    # Create Patient in HAPI first
    fhir_patient = {
        "resourceType": "Patient",
        "id": "concord-test-006",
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

    # Get the ID actually assigned by HAPI
    hapi_patient_id = created_patient["id"]

    # Use the actual HAPI Patient ID in the Condition reference
    condition = conditions[0]

    condition["subject"]["reference"] = (
        f"Patient/{hapi_patient_id}"
    )

    # Create Condition in HAPI
    result = create_resource("Condition", condition)

    assert result["resourceType"] == "Condition"
    assert result["id"]

    assert result["subject"]["reference"] == (
        f"Patient/{hapi_patient_id}"
    )