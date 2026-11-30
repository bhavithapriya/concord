from datetime import date

from app.schemas.common_patient import (
    CommonPatient,
    Observation,
    VitalSigns,
)
from fhir.observation_transformer import (
    common_patient_to_fhir_observations,
)


def test_common_patient_to_fhir_observations():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-004",
        concord_patient_id="concord-test-004",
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
            ),
            Observation(
                test="Hospital-local hemoglobin",
                code="HOSP-A-HB",
            ),
        ],
        vital_signs=[
            VitalSigns(
                heart_rate=72,
                temperature=36.8,
                respiratory_rate=18,
                spo2=98,
                weight=56,
                height=153,
                vital_date=date(2026, 10, 2),
            )
        ],
    )

    result = common_patient_to_fhir_observations(patient)

    # 2 lab observations + 6 vital signs
    assert len(result) == 8

    # -------------------------
    # Lab Observation
    # -------------------------
    lab = result[0]

    assert lab["resourceType"] == "Observation"
    assert lab["status"] == "final"

    assert lab["subject"]["reference"] == (
        "Patient/concord-test-004"
    )

    assert lab["code"]["coding"][0]["code"] == "718-7"
    assert lab["code"]["coding"][0]["system"] == "http://loinc.org"

    assert lab["valueQuantity"]["value"] == 13.5
    assert lab["valueQuantity"]["unit"] == "g/dL"

    assert lab["effectiveDateTime"] == "2026-10-02"

    local_lab = result[1]
    assert local_lab["code"]["coding"][0] == {
        "code": "HOSP-A-HB",
        "display": "Hospital-local hemoglobin",
    }

    # -------------------------
    # Vital Signs
    # -------------------------
    heart_rate = next(
        item
        for item in result
        if item["code"]["text"] == "Heart Rate"
    )

    assert heart_rate["resourceType"] == "Observation"
    assert heart_rate["category"][0]["coding"][0]["code"] == "vital-signs"
    assert heart_rate["code"]["coding"][0]["code"] == "8867-4"
    assert heart_rate["valueQuantity"]["value"] == 72

    spo2 = next(
        item
        for item in result
        if item["code"]["text"] == "Oxygen Saturation"
    )

    assert spo2["code"]["coding"][0]["code"] == "2708-6"
    assert spo2["valueQuantity"]["value"] == 98
    