from datetime import date
import pytest

from backend.app.schemas.common_patient import (
    CommonPatient,
    Observation,
    VitalSigns,
)
from fhir.observation_transformer import (
    common_patient_to_fhir_observations,
)
from fhir.patient_transformer import common_patient_to_fhir
from fhir.hapi_client import create_patient, create_resource

pytestmark = pytest.mark.integration


def test_create_observation_in_hapi():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-007",
        concord_patient_id="concord-test-007",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        observations=[
            Observation(
                test="Hemoglobin",
                code="718-7",
                value=13.5,
                unit="g/dL",
                reference_range="12-16",
                observation_date=date(2026, 10, 2),
            )
        ],
        vital_signs=[
            VitalSigns(
                heart_rate=72,
                vital_date=date(2026, 10, 2),
            )
        ],
    )

    # Convert CommonPatient → FHIR Observations
    observations = common_patient_to_fhir_observations(patient)

    assert len(observations) == 2

    # Create Patient in HAPI first
    fhir_patient = {
        "resourceType": "Patient",
        "id": "concord-test-007",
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

    # Use the actual HAPI Patient ID for both Observations
    for observation in observations:
        observation["subject"]["reference"] = (
            f"Patient/{hapi_patient_id}"
        )

    # Create Lab Observation
    lab_observation = observations[0]

    lab_result = create_resource(
        "Observation",
        lab_observation,
    )

    assert lab_result["resourceType"] == "Observation"
    assert lab_result["id"]
    assert lab_result["subject"]["reference"] == (
        f"Patient/{hapi_patient_id}"
    )

    # Create Vital Sign Observation
    vital_observation = observations[1]

    vital_result = create_resource(
        "Observation",
        vital_observation,
    )

    assert vital_result["resourceType"] == "Observation"
    assert vital_result["id"]
    assert vital_result["subject"]["reference"] == (
        f"Patient/{hapi_patient_id}"
    )


def test_create_blood_pressure_observation_in_hapi():
    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-BP",
        concord_patient_id="concord-test-bp",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        vital_signs=[
            VitalSigns(
                blood_pressure="120/80",
                vital_date=date(2026, 10, 2),
            )
        ],
    )
    observation = common_patient_to_fhir_observations(patient)[0]
    created_patient = create_patient(common_patient_to_fhir(patient))
    observation["subject"]["reference"] = f"Patient/{created_patient['id']}"

    result = create_resource("Observation", observation)

    assert result["resourceType"] == "Observation"
    assert result["code"]["coding"][0]["code"] == "85354-9"
    assert result["subject"]["reference"] == f"Patient/{created_patient['id']}"
    assert [component["valueQuantity"]["value"] for component in result["component"]] == [
        120.0,
        80.0,
    ]
    