from datetime import date

import pytest

from app.schemas.common_patient import (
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
from fhir.validator import validate_fhir_resource


def test_validate_fhir_mvp_resources():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-011",
        concord_patient_id="concord-test-011",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",

        encounters=[
            Encounter(
                encounter_id="ENC-011",
                type="outpatient",
                encounter_date=date(2026, 10, 2),
                reason="Follow-up",
                status="finished",
            )
        ],

        conditions=[
            Condition(
                diagnosis="Type 2 Diabetes Mellitus",
                code="E11",
                description="Type 2 diabetes mellitus",
                status="active",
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
            )
        ],

        vital_signs=[
            VitalSigns(
                heart_rate=72,
                spo2=98,
            )
        ],
    )

    resources = [
        common_patient_to_fhir(patient),
        *common_patient_to_fhir_encounters(patient),
        *common_patient_to_fhir_conditions(patient),
        *common_patient_to_fhir_observations(patient),
        *common_patient_to_fhir_medications(patient),
    ]

    for resource in resources:

        is_valid, errors = validate_fhir_resource(resource)

        print(
            "FHIR RESOURCE:",
            resource["resourceType"],
            "ERRORS:",
            errors,
        )

        assert is_valid is True
        assert errors == []


def test_invalid_fhir_resource():

    invalid_patient = {
        "resourceType": "Patient",
        "id": "invalid-patient",
    }

    is_valid, errors = validate_fhir_resource(invalid_patient)

    assert is_valid is False
    assert "Patient name is required" in errors


@pytest.mark.parametrize(
    "resource_type",
    [
        "DiagnosticReport",
        "CarePlan",
        "Immunization",
        "Device",
        "DocumentReference",
    ],
)
def test_unsupported_resource_types_are_rejected(resource_type):
    is_valid, errors = validate_fhir_resource(
        {
            "resourceType": resource_type,
            "id": "unsupported-resource",
        }
    )

    assert is_valid is False
    assert errors == [
        f"Unsupported FHIR resource type: {resource_type}"
    ]