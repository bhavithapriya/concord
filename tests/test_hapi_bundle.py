from datetime import date
import pytest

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
from fhir.validator import validate_fhir_bundle
from fhir.hapi_client import create_bundle

pytestmark = pytest.mark.integration


def test_create_fhir_bundle_in_hapi():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TEST-013",
        concord_patient_id="concord-test-013",
        first_name="Priya",
        last_name="Sharma",
        date_of_birth=date(2002, 6, 14),
        gender="female",
        encounters=[
            Encounter(
                encounter_id="ENC-013",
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
        "id": "bundle-test-013",
        "type": "collection",
        "entry": [
            {
                "resource": resource
            }
            for resource in resources
        ],
    }

    # Validate Bundle before sending to HAPI
    is_valid, errors = validate_fhir_bundle(bundle)

    assert is_valid is True
    assert errors == []

    # Send Bundle to HAPI FHIR
    result = create_bundle(bundle)

    assert result["resourceType"] == "Bundle"
    assert result["id"]
    assert result["type"] == "collection"
    assert result["entry"]
    