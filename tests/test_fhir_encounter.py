from datetime import date

from backend.app.schemas.common_patient import (
    CommonPatient,
    Encounter,
)
from fhir.encounter_transformer import (
    common_patient_to_fhir_encounters,
)


def test_common_patient_to_fhir_encounters():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-009",
        concord_patient_id="concord-test-009",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        encounters=[
            Encounter(
                encounter_id="ENC-001",
                type="outpatient",
                encounter_date=date(2026, 10, 2),
                reason="Routine follow-up",
                status="finished",
            )
        ],
    )

    result = common_patient_to_fhir_encounters(patient)

    assert len(result) == 1

    encounter = result[0]

    assert encounter["resourceType"] == "Encounter"
    assert encounter["id"] == "ENC-001"
    assert encounter["status"] == "finished"

    assert encounter["subject"]["reference"] == (
        "Patient/concord-test-009"
    )

    assert encounter["class"]["code"] == "outpatient"
    assert encounter["class"]["display"] == "outpatient"

    assert encounter["reasonCode"][0]["text"] == (
        "Routine follow-up"
    )

    assert encounter["period"]["start"] == "2026-10-02"