from datetime import date

import pytest
import requests

from app.schemas.common_patient import (
    CommonPatient,
    Condition,
    Encounter,
    Medication,
    Observation,
    VitalSigns,
    Procedure,
    Allergy,
)

from uuid import uuid4
from fhir.patient_transformer import common_patient_to_fhir
from fhir.encounter_transformer import common_patient_to_fhir_encounters
from fhir.condition_transformer import common_patient_to_fhir_conditions
from fhir.observation_transformer import common_patient_to_fhir_observations
from fhir.medication_transformer import common_patient_to_fhir_medications
from fhir.procedure_transformer import common_patient_to_fhir_procedures
from fhir.allergy_transformer import common_patient_to_fhir_allergies

from fhir.validator import validate_fhir_bundle
from fhir.hapi_client import (
    execute_transaction_bundle,
    get_patient,
    HAPI_FHIR_BASE_URL,
)


pytestmark = pytest.mark.integration


def test_execute_fhir_transaction_bundle():

    patient = CommonPatient(
        source_patient_id="HOSP-A-TRANSACTION-013",
        concord_patient_id="concord-transaction-013",
        first_name="Transaction",
        last_name="Test",
        date_of_birth=date(2002, 6, 14),
        gender="female",

        encounters=[
            Encounter(
                encounter_id="ENC-TRANSACTION-013",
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

        procedures=[
            Procedure(
                procedure="Blood glucose monitoring",
                code="43491000",
                procedure_date=date(2026, 10, 2),
                status="completed",
            )
        ],

        allergies=[
            Allergy(
                allergen="Peanuts",
                reaction="Urticaria",
                severity="moderate",
                status="active",
            )
        ],
    )

    # Convert CommonPatient into seven FHIR resource types
    resources = [
        common_patient_to_fhir(patient),
        *common_patient_to_fhir_encounters(patient),
        *common_patient_to_fhir_conditions(patient),
        *common_patient_to_fhir_observations(patient),
        *common_patient_to_fhir_medications(patient),
        *common_patient_to_fhir_procedures(patient),
        *common_patient_to_fhir_allergies(patient),
    ]

    # Build FHIR transaction Bundle
    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": resource,
                "request": {
                    "method": "PUT",
                    "url": (
                        f"{resource['resourceType']}/{resource['id']}"
                    ),
                },
            }
            for resource in resources
        ],
    }

    # Validate Bundle structure
    is_valid, errors = validate_fhir_bundle(bundle)

    assert is_valid is True, errors

    # Execute transaction on HAPI FHIR server
    result = execute_transaction_bundle(bundle)

    # Verify transaction response
    assert result["resourceType"] == "Bundle"
    assert result["type"] == "transaction-response"
    assert len(result["entry"]) == len(resources)

    # Verify Patient persistence
    saved_patient = get_patient("concord-transaction-013")

    assert saved_patient["resourceType"] == "Patient"
    assert saved_patient["id"] == "concord-transaction-013"

    # Verify persistence and Patient references
    for resource in resources:

        resource_type = resource["resourceType"]
        resource_id = resource["id"]

        response = requests.get(
            f"{HAPI_FHIR_BASE_URL}/{resource_type}/{resource_id}",
            headers={"Accept": "application/fhir+json"},
            timeout=30,
        )

        assert response.status_code == 200, (
            f"{resource_type}/{resource_id} was not persisted. "
            f"Response: {response.text}"
        )

        saved_resource = response.json()

        assert saved_resource["resourceType"] == resource_type

        if resource_type == "Patient":
            continue

        # AllergyIntolerance uses patient.reference
        if resource_type == "AllergyIntolerance":
            assert (
                saved_resource["patient"]["reference"]
                == "Patient/concord-transaction-013"
            )

        # Other clinical resources use subject.reference
        else:
            assert (
                saved_resource["subject"]["reference"]
                == "Patient/concord-transaction-013"
            )

def test_fhir_transaction_atomicity():

    # Generate a unique Patient ID for this test
    patient_id = f"concord-atomicity-{uuid4().hex[:8]}"

    valid_patient = {
        "resourceType": "Patient",
        "id": patient_id,
        "active": True,
        "name": [
            {
                "use": "official",
                "family": "AtomicityTest",
                "given": ["Transaction"],
            }
        ],
        "gender": "female",
    }

    # Deliberately create a resource/request URL mismatch.
    invalid_observation = {
        "resourceType": "Observation",
        "id": f"{patient_id}-observation",
        "status": "final",
        "code": {
            "text": "Atomicity test observation",
        },
    }

    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": valid_patient,
                "request": {
                    "method": "PUT",
                    "url": f"Patient/{patient_id}",
                },
            },
            {
                "resource": invalid_observation,
                "request": {
                    "method": "PUT",
                    "url": f"Condition/{patient_id}-observation",
                },
            },
        ],
    }

    # HAPI should reject the entire transaction
    with pytest.raises(RuntimeError):
        execute_transaction_bundle(bundle)

    # Verify that the valid Patient was not partially persisted
    response = requests.get(
        f"{HAPI_FHIR_BASE_URL}/Patient/{patient_id}",
        headers={"Accept": "application/fhir+json"},
        timeout=30,
    )

    assert response.status_code == 404, (
        "Transaction atomicity failed: "
        "Patient was persisted despite transaction failure."
    )