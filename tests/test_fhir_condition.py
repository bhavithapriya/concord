from datetime import date

from backend.app.schemas.common_patient import CommonPatient, Condition
from fhir.condition_transformer import common_patient_to_fhir_conditions


def test_common_patient_to_fhir_conditions():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-003",
        concord_patient_id="concord-test-003",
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

    result = common_patient_to_fhir_conditions(patient)

    assert len(result) == 1

    condition = result[0]

    assert condition["resourceType"] == "Condition"

    assert condition["subject"]["reference"] == (
        "Patient/concord-test-003"
    )

    assert condition["code"]["coding"][0]["code"] == "E11"

    assert condition["code"]["coding"][0]["display"] == (
        "Type 2 diabetes mellitus"
    )

    assert condition["onsetDateTime"] == "2024-01-10"