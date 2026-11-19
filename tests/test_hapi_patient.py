from datetime import date
import pytest

from backend.app.schemas.common_patient import CommonPatient
from fhir.patient_transformer import common_patient_to_fhir
from fhir.hapi_client import create_patient, get_patient

pytestmark = pytest.mark.integration


def test_create_and_get_patient_in_hapi():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-002",
        concord_patient_id="concord-test-002",
        first_name="Priya",
        last_name="Sharma",
        middle_name="P",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        phone="9876543210",
        email="priya.test2@example.com",
        address="Test Address",
        postal_code="517001",
        marital_status="Single",
    )

    fhir_patient = common_patient_to_fhir(patient)

    # Create Patient in HAPI FHIR
    created = create_patient(fhir_patient)

    assert created["resourceType"] == "Patient"
    assert created["id"]

    # Read the Patient back from HAPI FHIR
    patient_id = created["id"]
    retrieved = get_patient(patient_id)

    assert retrieved["resourceType"] == "Patient"
    assert retrieved["id"] == patient_id
    assert retrieved["name"][0]["family"] == "Sharma"
    assert retrieved["name"][0]["given"][0] == "Priya"