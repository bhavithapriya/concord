from datetime import date

from backend.app.schemas.common_patient import CommonPatient
from fhir.patient_transformer import common_patient_to_fhir
from fhir.validator import validate_fhir_patient


def test_common_patient_to_fhir():

    patient = CommonPatient(
        source_patient_id="HOSP-A-001",
        concord_patient_id="test-concord-001",
        first_name="Vamakshi",
        last_name="Dalia",
        middle_name="H",
        date_of_birth=date(1950, 9, 7),
        gender="F",
        phone="9077560858",
        email="vamakshi.dalia@example.com",
        address="70, Sarin Road",
        postal_code="145768",
        marital_status="Married",
    )

    result = common_patient_to_fhir(patient)

    assert result["resourceType"] == "Patient"
    assert result["id"] == "test-concord-001"

    assert result["name"][0]["family"] == "Dalia"
    assert result["name"][0]["given"] == ["Vamakshi", "H"]

    assert result["birthDate"] == "1950-09-07"
    assert result["gender"] == "female"

    assert result["telecom"][0]["system"] == "phone"
    assert result["telecom"][1]["system"] == "email"

    assert result["address"][0]["postalCode"] == "145768"

def test_validate_fhir_patient():

    patient = {
        "resourceType": "Patient",
        "id": "test-concord-001",
        "name": [
            {
                "family": "Dalia",
                "given": ["Vamakshi", "H"],
            }
        ],
        "gender": "female",
        "birthDate": "1950-09-07",
    }

    is_valid, errors = validate_fhir_patient(patient)

    assert is_valid is True
    assert errors == []