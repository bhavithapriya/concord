"""
Regression tests for Concord Phase 2:
FHIR Identity, Reference Integrity, Normalization, and Validation.
"""

from datetime import date
from uuid import uuid4
import pytest

from app.schemas.common_patient import (
    CommonPatient,
    Encounter,
    Condition,
    Medication,
    Observation,
    VitalSigns,
    Procedure,
    Allergy,
)

from fhir.patient_transformer import (
    common_patient_to_fhir,
    normalize_source_system,
    CONCORD_IDENTIFIER_SYSTEM,
    SOURCE_IDENTIFIER_SYSTEMS,
)
from fhir.encounter_transformer import common_patient_to_fhir_encounters
from fhir.condition_transformer import common_patient_to_fhir_conditions
from fhir.medication_transformer import common_patient_to_fhir_medications
from fhir.observation_transformer import common_patient_to_fhir_observations
from fhir.procedure_transformer import common_patient_to_fhir_procedures
from fhir.allergy_transformer import common_patient_to_fhir_allergies
from fhir.validator import validate_fhir_resource, validate_fhir_bundle


def test_source_system_normalization():
    """Verify source system string normalization across casing, hyphens, and underscores."""
    assert normalize_source_system("hospital a") == "hospital a"
    assert normalize_source_system("Hospital A") == "hospital a"
    assert normalize_source_system("hospital_a") == "hospital a"
    assert normalize_source_system("hospital-a") == "hospital a"
    assert normalize_source_system("  HOSPITAL_A  ") == "hospital a"
    assert normalize_source_system("hospital b") == "hospital b"
    assert normalize_source_system("Hospital-B") == "hospital b"
    assert normalize_source_system("HOSPITAL_B") == "hospital b"


def test_patient_preserves_both_hospital_identifiers():
    """Verify canonical Patient resource preserves both hospital source identifiers."""
    concord_uuid = str(uuid4())
    patient = CommonPatient(
        source_patient_id="HOSP-A-999",
        concord_patient_id=concord_uuid,
        first_name="Jane",
        last_name="Doe",
        gender="female",
    )

    source_identifiers = [
        {"source_system": "hospital_a", "source_patient_id": "HOSP-A-999"},
        {"source_system": "Hospital-B", "source_patient_id": "HOSP-B-888"},
    ]

    fhir_patient = common_patient_to_fhir(
        patient,
        source_identifiers=source_identifiers,
    )

    assert fhir_patient["id"] == concord_uuid
    identifiers = fhir_patient["identifier"]
    assert len(identifiers) == 3

    # Canonical Concord identifier
    assert identifiers[0] == {
        "system": CONCORD_IDENTIFIER_SYSTEM,
        "value": concord_uuid,
    }

    # Hospital A identifier
    assert identifiers[1] == {
        "system": SOURCE_IDENTIFIER_SYSTEMS["hospital a"],
        "value": "HOSP-A-999",
    }

    # Hospital B identifier
    assert identifiers[2] == {
        "system": SOURCE_IDENTIFIER_SYSTEMS["hospital b"],
        "value": "HOSP-B-888",
    }


def test_patient_rejects_unsupported_source_system():
    """Verify Patient conversion raises ValueError on unknown source system."""
    patient = CommonPatient(
        source_patient_id="HOSP-X-111",
        concord_patient_id=str(uuid4()),
        first_name="John",
        last_name="Smith",
        gender="male",
    )

    with pytest.raises(ValueError, match="Unsupported source system"):
        common_patient_to_fhir(
            patient,
            source_identifiers=[
                {"source_system": "hospital_c", "source_patient_id": "HOSP-C-111"}
            ],
        )


def test_stable_resource_ids_after_record_reordering():
    """
    Verify FHIR resource IDs remain deterministic and stable regardless
    of list ordering when persistent UUIDs are provided.
    """
    patient_id = str(uuid4())
    cond1_id = str(uuid4())
    cond2_id = str(uuid4())
    med1_id = str(uuid4())
    med2_id = str(uuid4())

    cond1 = Condition(
        condition_id=cond1_id,
        diagnosis="Hypertension",
        code="I10",
        status="active",
    )
    cond2 = Condition(
        condition_id=cond2_id,
        diagnosis="Asthma",
        code="J45",
        status="active",
    )

    med1 = Medication(
        medication_id=med1_id,
        medication="Lisinopril",
        status="active",
    )
    med2 = Medication(
        medication_id=med2_id,
        medication="Albuterol",
        status="active",
    )

    # Order 1: cond1, cond2
    patient_order1 = CommonPatient(
        source_patient_id="P1",
        concord_patient_id=patient_id,
        first_name="Test",
        last_name="Patient",
        gender="other",
        conditions=[cond1, cond2],
        medications=[med1, med2],
    )

    fhir_conds_1 = common_patient_to_fhir_conditions(patient_order1)
    fhir_meds_1 = common_patient_to_fhir_medications(patient_order1)

    # Order 2: cond2, cond1
    patient_order2 = CommonPatient(
        source_patient_id="P1",
        concord_patient_id=patient_id,
        first_name="Test",
        last_name="Patient",
        gender="other",
        conditions=[cond2, cond1],
        medications=[med2, med1],
    )

    fhir_conds_2 = common_patient_to_fhir_conditions(patient_order2)
    fhir_meds_2 = common_patient_to_fhir_medications(patient_order2)

    # IDs for cond1 and cond2 must be preserved regardless of position
    cond_id_map_1 = {c["code"]["text"]: c["id"] for c in fhir_conds_1}
    cond_id_map_2 = {c["code"]["text"]: c["id"] for c in fhir_conds_2}

    assert cond_id_map_1["Hypertension"] == cond1_id
    assert cond_id_map_2["Hypertension"] == cond1_id
    assert cond_id_map_1["Asthma"] == cond2_id
    assert cond_id_map_2["Asthma"] == cond2_id

    # IDs for med1 and med2 must be preserved regardless of position
    med_id_map_1 = {m["medicationCodeableConcept"]["text"]: m["id"] for m in fhir_meds_1}
    med_id_map_2 = {m["medicationCodeableConcept"]["text"]: m["id"] for m in fhir_meds_2}

    assert med_id_map_1["Lisinopril"] == med1_id
    assert med_id_map_2["Lisinopril"] == med1_id
    assert med_id_map_1["Albuterol"] == med2_id
    assert med_id_map_2["Albuterol"] == med2_id


def test_existing_ids_unchanged_after_inserting_new_records():
    """Verify adding a new record does not shift existing persistent IDs."""
    patient_id = str(uuid4())
    proc1_id = str(uuid4())
    proc2_id = str(uuid4())
    new_proc_id = str(uuid4())

    proc1 = Procedure(procedure_id=proc1_id, procedure="Echocardiogram", status="completed")
    proc2 = Procedure(procedure_id=proc2_id, procedure="Chest X-Ray", status="completed")
    new_proc = Procedure(procedure_id=new_proc_id, procedure="Blood Draw", status="completed")

    # Initial set: proc1, proc2
    patient_initial = CommonPatient(
        source_patient_id="P1",
        concord_patient_id=patient_id,
        first_name="Test",
        last_name="Patient",
        gender="male",
        procedures=[proc1, proc2],
    )
    initial_fhir = common_patient_to_fhir_procedures(patient_initial)

    # Insert new_proc at the front: [new_proc, proc1, proc2]
    patient_expanded = CommonPatient(
        source_patient_id="P1",
        concord_patient_id=patient_id,
        first_name="Test",
        last_name="Patient",
        gender="male",
        procedures=[new_proc, proc1, proc2],
    )
    expanded_fhir = common_patient_to_fhir_procedures(patient_expanded)

    assert len(initial_fhir) == 2
    assert len(expanded_fhir) == 3

    initial_map = {p["code"]["text"]: p["id"] for p in initial_fhir}
    expanded_map = {p["code"]["text"]: p["id"] for p in expanded_fhir}

    # proc1 and proc2 IDs must remain identical
    assert initial_map["Echocardiogram"] == proc1_id
    assert expanded_map["Echocardiogram"] == proc1_id
    assert initial_map["Chest X-Ray"] == proc2_id
    assert expanded_map["Chest X-Ray"] == proc2_id
    assert expanded_map["Blood Draw"] == new_proc_id


def test_deterministic_vitalsign_observation_compound_ids():
    """Verify deterministic compound IDs for VitalSign observations."""
    patient_id = str(uuid4())
    vital_id = str(uuid4())

    vital = VitalSigns(
        vital_sign_id=vital_id,
        blood_pressure="120/80",
        heart_rate=75.0,
        temperature=37.0,
        respiratory_rate=16.0,
        spo2=99.0,
        weight=70.0,
        height=175.0,
        vital_date=date(2026, 11, 1),
    )

    patient = CommonPatient(
        source_patient_id="P1",
        concord_patient_id=patient_id,
        first_name="Vital",
        last_name="Test",
        gender="female",
        vital_signs=[vital],
    )

    fhir_obs = common_patient_to_fhir_observations(patient)

    # 1 BP panel + 6 individual vitals = 7 Observations
    assert len(fhir_obs) == 7

    obs_id_map = {obs["code"]["text"]: obs["id"] for obs in fhir_obs}

    assert obs_id_map["Blood pressure"] == f"{patient_id}-vital-{vital_id}-bp"
    assert obs_id_map["Heart Rate"] == f"{patient_id}-vital-{vital_id}-hr"
    assert obs_id_map["Body Temperature"] == f"{patient_id}-vital-{vital_id}-temp"
    assert obs_id_map["Respiratory Rate"] == f"{patient_id}-vital-{vital_id}-rr"
    assert obs_id_map["Oxygen Saturation"] == f"{patient_id}-vital-{vital_id}-spo2"
    assert obs_id_map["Body Weight"] == f"{patient_id}-vital-{vital_id}-weight"
    assert obs_id_map["Body Height"] == f"{patient_id}-vital-{vital_id}-height"


def test_backward_compatible_fallback_when_ids_missing():
    """Verify graceful fallback when clinical IDs are None."""
    patient_id = "test-patient-fallback"

    patient = CommonPatient(
        source_patient_id=patient_id,
        first_name="Fallback",
        last_name="Test",
        gender="male",
        encounters=[
            Encounter(type="ambulatory", status="finished"),
            Encounter(type="inpatient", status="finished"),
        ],
        conditions=[
            Condition(diagnosis="Headache", status="active"),
        ],
        medications=[
            Medication(medication="Aspirin", status="active"),
        ],
        observations=[
            Observation(test="Glucose", value=95.0),
        ],
        vital_signs=[
            VitalSigns(blood_pressure="118/76", heart_rate=68.0),
        ],
        procedures=[
            Procedure(procedure="ECG", status="completed"),
        ],
        allergies=[
            Allergy(allergen="Penicillin", status="active"),
        ],
    )

    encounters = common_patient_to_fhir_encounters(patient)
    assert encounters[0]["id"] == f"{patient_id}-encounter-1"
    assert encounters[1]["id"] == f"{patient_id}-encounter-2"

    conditions = common_patient_to_fhir_conditions(patient)
    assert conditions[0]["id"] == f"{patient_id}-condition-1"

    medications = common_patient_to_fhir_medications(patient)
    assert medications[0]["id"] == f"{patient_id}-medication-1"

    observations = common_patient_to_fhir_observations(patient)
    assert observations[0]["id"] == f"{patient_id}-observation-1"
    assert observations[1]["id"] == f"{patient_id}-vital-1"  # BP
    assert observations[2]["id"] == f"{patient_id}-vital-2"  # HR

    procedures = common_patient_to_fhir_procedures(patient)
    assert procedures[0]["id"] == f"{patient_id}-procedure-1"

    allergies = common_patient_to_fhir_allergies(patient)
    assert allergies[0]["id"] == f"{patient_id}-allergy-1"


def test_patient_reference_integrity_across_all_resources():
    """Verify all clinical resources reference the correct Concord Patient UUID."""
    concord_id = str(uuid4())
    expected_ref = f"Patient/{concord_id}"

    patient = CommonPatient(
        source_patient_id="SRC-REF-001",
        concord_patient_id=concord_id,
        first_name="Ref",
        last_name="Check",
        gender="female",
        encounters=[Encounter(encounter_id=str(uuid4()), type="emergency", status="finished")],
        conditions=[Condition(condition_id=str(uuid4()), diagnosis="Flu", status="active")],
        medications=[Medication(medication_id=str(uuid4()), medication="Tamiflu", status="active")],
        observations=[Observation(observation_id=str(uuid4()), test="WBC", value=6.0)],
        vital_signs=[VitalSigns(vital_sign_id=str(uuid4()), heart_rate=80.0)],
        procedures=[Procedure(procedure_id=str(uuid4()), procedure="Swab", status="completed")],
        allergies=[Allergy(allergy_id=str(uuid4()), allergen="Latex", status="active")],
    )

    enc = common_patient_to_fhir_encounters(patient)[0]
    assert enc["subject"]["reference"] == expected_ref

    cond = common_patient_to_fhir_conditions(patient)[0]
    assert cond["subject"]["reference"] == expected_ref

    med = common_patient_to_fhir_medications(patient)[0]
    assert med["subject"]["reference"] == expected_ref

    obs_lab = common_patient_to_fhir_observations(patient)[0]
    assert obs_lab["subject"]["reference"] == expected_ref

    obs_vital = common_patient_to_fhir_observations(patient)[1]
    assert obs_vital["subject"]["reference"] == expected_ref

    proc = common_patient_to_fhir_procedures(patient)[0]
    assert proc["subject"]["reference"] == expected_ref

    allergy = common_patient_to_fhir_allergies(patient)[0]
    assert allergy["patient"]["reference"] == expected_ref


def test_encounter_class_validation():
    """Verify mandatory Encounter.class validation in FHIR R4 validator."""
    valid_encounter = {
        "resourceType": "Encounter",
        "id": "enc-001",
        "status": "finished",
        "class": {
            "code": "AMB",
            "display": "ambulatory",
        },
        "subject": {"reference": "Patient/pat-001"},
    }

    is_valid, errors = validate_fhir_resource(valid_encounter)
    assert is_valid is True
    assert errors == []

    # Encounter lacking class
    invalid_encounter = {
        "resourceType": "Encounter",
        "id": "enc-002",
        "status": "finished",
        "subject": {"reference": "Patient/pat-001"},
    }

    is_valid, errors = validate_fhir_resource(invalid_encounter)
    assert is_valid is False
    assert "Encounter class is required" in errors


def test_transaction_bundle_validation_rules():
    """Verify transaction Bundle validates request.method and request.url."""
    valid_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "pat-001",
                    "name": [{"family": "Doe", "given": ["John"]}],
                },
                "request": {
                    "method": "PUT",
                    "url": "Patient/pat-001",
                },
            }
        ],
    }

    is_valid, errors = validate_fhir_bundle(valid_bundle)
    assert is_valid is True
    assert errors == []

    # Missing request block in transaction Bundle
    no_request_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "pat-001",
                    "name": [{"family": "Doe", "given": ["John"]}],
                }
            }
        ],
    }
    is_valid, errors = validate_fhir_bundle(no_request_bundle)
    assert is_valid is False
    assert "Entry 0: request is required for transaction Bundle" in errors

    # Invalid request.method
    invalid_method_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "pat-001",
                    "name": [{"family": "Doe", "given": ["John"]}],
                },
                "request": {
                    "method": "INVALID_METHOD",
                    "url": "Patient/pat-001",
                },
            }
        ],
    }
    is_valid, errors = validate_fhir_bundle(invalid_method_bundle)
    assert is_valid is False
    assert any("invalid request.method 'INVALID_METHOD'" in e for e in errors)

    # Missing request.url
    missing_url_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "pat-001",
                    "name": [{"family": "Doe", "given": ["John"]}],
                },
                "request": {
                    "method": "PUT",
                    "url": "",
                },
            }
        ],
    }
    is_valid, errors = validate_fhir_bundle(missing_url_bundle)
    assert is_valid is False
    assert "Entry 0: request.url is required" in errors
