from datetime import date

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
from fhir.validator import validate_fhir_bundle


def test_validate_fhir_bundle():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-012",
        concord_patient_id="concord-test-012",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",

        encounters=[
            Encounter(
                encounter_id="ENC-012",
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

    bundle = {
        "resourceType": "Bundle",
        "id": "bundle-test-012",
        "type": "collection",
        "entry": [
            {
                "resource": resource
            }
            for resource in resources
        ],
    }

    is_valid, errors = validate_fhir_bundle(bundle)

    assert is_valid is True
    assert errors == []

    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "collection"
    assert len(bundle["entry"]) == 7


def test_bundle_rejects_unsupported_resource_type():
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "resource": {
                    "resourceType": "DiagnosticReport",
                    "id": "unsupported-report",
                }
            }
        ],
    }

    is_valid, errors = validate_fhir_bundle(bundle)

    assert is_valid is False
    assert errors == [
        "Entry 0: Unsupported FHIR resource type: DiagnosticReport"
    ]