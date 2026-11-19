import pytest

from backend.app.services.data_ingestion import (
    load_hospital_b,
    normalize_hospital_b,
    validate_hospital_a_records,
)
from backend.app.schemas.common_patient import (
    Allergy,
    CommonPatient,
    Condition,
    Medication,
    Observation,
    Procedure,
)
from fhir.allergy_transformer import common_patient_to_fhir_allergies
from fhir.condition_transformer import common_patient_to_fhir_conditions
from fhir.medication_transformer import common_patient_to_fhir_medications
from fhir.observation_transformer import common_patient_to_fhir_observations
from fhir.procedure_transformer import common_patient_to_fhir_procedures


def test_hospital_b_uses_icd10_condition_code():
    source_record = load_hospital_b()[0]
    normalized = normalize_hospital_b([source_record])[0]
    assert normalized["conditions"][0]["code"] == source_record["conditions"][0][
        "icd10"
    ]


def test_fhir_ids_fall_back_to_source_patient_id():
    patient = CommonPatient(
        source_patient_id="HOSP-A-1",
        first_name="Test",
        last_name="Patient",
        gender="unknown",
        conditions=[Condition(diagnosis="Condition")],
        medications=[Medication(medication="Medication")],
        observations=[Observation(test="Observation", value=1)],
        procedures=[Procedure(procedure="Procedure", status="Completed")],
        allergies=[Allergy(allergen="Pollen", reaction="Sneezing", severity="Moderate")],
    )

    condition = common_patient_to_fhir_conditions(patient)[0]
    medication = common_patient_to_fhir_medications(patient)[0]
    observation = common_patient_to_fhir_observations(patient)[0]
    procedure = common_patient_to_fhir_procedures(patient)[0]
    allergy = common_patient_to_fhir_allergies(patient)[0]

    assert condition["id"] == "HOSP-A-1-condition-1"
    assert medication["id"] == "HOSP-A-1-medication-1"
    assert observation["id"] == "HOSP-A-1-observation-1"
    assert procedure["id"] == "HOSP-A-1-procedure-1"
    assert procedure["status"] == "completed"
    assert allergy["id"] == "HOSP-A-1-allergy-1"
    assert "criticality" not in allergy
    assert allergy["reaction"][0]["severity"] == "moderate"


def test_validation_errors_are_not_silently_discarded():
    with pytest.raises(ValueError, match="Hospital A patient invalid"):
        validate_hospital_a_records(
            [
                {
                    "source_patient_id": "invalid",
                    "first_name": None,
                    "last_name": None,
                    "gender": None,
                }
            ]
        )
