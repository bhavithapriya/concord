import json
from datetime import date

from backend.app.schemas.common_patient import (
    CommonPatient,
    Condition,
    Encounter,
    Medication,
    Observation,
    VitalSigns,
)

from fhir.patient_transformer import common_patient_to_fhir
from fhir.encounter_transformer import common_patient_to_fhir_encounters
from fhir.condition_transformer import common_patient_to_fhir_conditions
from fhir.observation_transformer import common_patient_to_fhir_observations
from fhir.medication_transformer import common_patient_to_fhir_medications


def test_fhir_json_output():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-010",
        concord_patient_id="concord-test-010",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",

        encounters=[
            Encounter(
                encounter_id="ENC-010",
                type="outpatient",
                encounter_date=date(2026, 10, 2),
                reason="Routine follow-up",
                status="finished",
            )
        ],

        conditions=[
            Condition(
                diagnosis="Type 2 Diabetes Mellitus",
                code="E11",
                description="Type 2 diabetes mellitus",
                status="active",
                onset_date=date(2024, 1, 10),
            )
        ],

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
                spo2=98,
                vital_date=date(2026, 10, 2),
            )
        ],
    )

    fhir_resources = [
        common_patient_to_fhir(patient),
        *common_patient_to_fhir_encounters(patient),
        *common_patient_to_fhir_conditions(patient),
        *common_patient_to_fhir_observations(patient),
        *common_patient_to_fhir_medications(patient),
    ]

    # Verify every resource can be serialized to valid JSON
    json_output = json.dumps(fhir_resources)

    assert json_output

    # Verify JSON can be loaded back
    parsed_output = json.loads(json_output)

    assert isinstance(parsed_output, list)
    assert len(parsed_output) == 7

    # Verify every resource has a FHIR resourceType
    for resource in parsed_output:
        assert "resourceType" in resource

    resource_types = [
        resource["resourceType"]
        for resource in parsed_output
    ]

    assert "Patient" in resource_types
    assert "Encounter" in resource_types
    assert "Condition" in resource_types
    assert "Observation" in resource_types
    assert "MedicationRequest" in resource_types