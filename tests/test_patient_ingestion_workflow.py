from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.base import Base
from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
    VitalSign,
)
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.schemas.common_patient import (
    Allergy as CommonAllergy,
    CommonPatient,
    Condition as CommonCondition,
    Encounter as CommonEncounter,
    Medication as CommonMedication,
    Observation as CommonObservation,
    Procedure as CommonProcedure,
    VitalSigns,
)
from app.services.data_ingestion import (
    load_hospital_a,
    load_hospital_b,
    normalize_hospital_a,
    normalize_hospital_b,
    validate_hospital_a_records,
    validate_hospital_b_records,
)
from app.services.identity_resolution import (
     CLINICAL_MODELS,
    apply_reviewed_identity_decision,
)
from app.services.patient_ingestion import ingest_source_patients
from app.services.patient_mapper import db_patient_to_common_patient


@pytest.fixture
def db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    tables = [
        ConcordPatient.__table__,
        PatientSource.__table__,
        Encounter.__table__,
        Condition.__table__,
        Medication.__table__,
        Observation.__table__,
        VitalSign.__table__,
        Procedure.__table__,
        Allergy.__table__,
    ]
    Base.metadata.create_all(engine, tables=tables)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.mark.parametrize(
    ("source_system", "patients"),
    [
        (
            "hospital_a",
            validate_hospital_a_records(
                normalize_hospital_a(load_hospital_a())
            )[:1],
        ),
        (
            "hospital_b",
            validate_hospital_b_records(
                normalize_hospital_b(load_hospital_b())
            )[:1],
        ),
    ],
)
def test_hospital_import_creates_linked_source_and_clinical_records(
    db,
    source_system,
    patients,
):
    result = ingest_source_patients(db, source_system, patients)

    assert result["imported_count"] == 1
    assert result["existing_count"] == 0
    source_info = result["source_records"][0]
    source = db.get(PatientSource, source_info["source_record_id"])
    concord_patient = db.get(
        ConcordPatient,
        source_info["concord_patient_id"],
    )

    assert source is not None
    assert source.source_system == source_system
    assert source.source_patient_id == patients[0].source_patient_id
    assert source.concord_patient_id == concord_patient.concord_patient_id
    assert concord_patient.first_name == patients[0].first_name
    assert (
        db.query(Encounter)
        .filter(
            Encounter.concord_patient_id
            == source.concord_patient_id
        )
        .count()
        == len(patients[0].encounters)
    )
    assert (
        db.query(VitalSign)
        .filter(
            VitalSign.concord_patient_id
            == source.concord_patient_id
        )
        .count()
        == len(patients[0].vital_signs)
    )

    repeated = ingest_source_patients(db, source_system, patients)
    assert repeated["imported_count"] == 0
    assert repeated["existing_count"] == 1
    assert (
        repeated["source_records"][0]["source_record_id"]
        == source.source_record_id
    )
    assert db.query(ConcordPatient).count() == 1


def test_only_human_approved_cross_hospital_match_merges_identities(db):
    shared = {
        "first_name": "Asha",
        "last_name": "Rao",
        "date_of_birth": date(1980, 5, 12),
        "gender": "female",
        "phone": "5551234567",
    }
    patient_a = CommonPatient(
        source_patient_id="A-100",
        **shared,
        medications=[CommonMedication(medication="Medicine A")],
    )
    patient_b = CommonPatient(
        source_patient_id="B-900",
        **shared,
        email="asha@example.test",
        conditions=[CommonCondition(diagnosis="Condition B")],
        observations=[CommonObservation(test="Lab B", value=4.2)],
        vital_signs=[VitalSigns(heart_rate=70)],
        procedures=[CommonProcedure(procedure="Procedure B")],
        allergies=[CommonAllergy(allergen="Allergen B")],
        encounters=[CommonEncounter(type="outpatient", status="finished")],
    )

    imported_a = ingest_source_patients(db, "hospital_a", [patient_a])
    imported_b = ingest_source_patients(db, "hospital_b", [patient_b])
    source_a_id = imported_a["source_records"][0]["source_record_id"]
    source_b_id = imported_b["source_records"][0]["source_record_id"]
    source_a = db.get(PatientSource, source_a_id)
    source_b = db.get(PatientSource, source_b_id)
    original_a_concord_id = source_a.concord_patient_id
    original_b_concord_id = source_b.concord_patient_id

    mapped = db_patient_to_common_patient(db, source_b)
    assert mapped.source_patient_id == "B-900"
    assert mapped.first_name == "Asha"

    assert (
        apply_reviewed_identity_decision(
            db,
            source_a_id,
            source_b_id,
            "REVIEW",
        )
        is None
    )
    assert source_a.concord_patient_id != source_b.concord_patient_id

    canonical_id = apply_reviewed_identity_decision(
        db,
        source_a_id,
        source_b_id,
        "MATCH",
    )
    db.commit()
    db.expire_all()

    linked_sources = [
        db.get(PatientSource, source_a_id),
        db.get(PatientSource, source_b_id),
    ]
    assert canonical_id == original_a_concord_id
    assert all(
        source.concord_patient_id == canonical_id
        for source in linked_sources
    )
    assert db.get(ConcordPatient, original_b_concord_id) is None
    assert db.query(Medication).filter(
        Medication.concord_patient_id == canonical_id
    ).count() == 1
    assert db.query(Condition).filter(
        Condition.concord_patient_id == canonical_id
    ).count() == 1
    assert db.query(Observation).filter(
        Observation.concord_patient_id == canonical_id
    ).count() == 1
    assert db.query(VitalSign).filter(
        VitalSign.concord_patient_id == canonical_id
    ).count() == 1
    assert db.query(Encounter).filter(
        Encounter.concord_patient_id == canonical_id
    ).count() == 1
    assert db.query(Procedure).filter(
        Procedure.concord_patient_id == canonical_id
    ).count() == 1
    assert db.query(Allergy).filter(
        Allergy.concord_patient_id == canonical_id
    ).count() == 1
    assert db.get(ConcordPatient, canonical_id).email == "asha@example.test"


def test_same_hospital_sources_cannot_be_merged(db):
    patient_a = CommonPatient(
        source_patient_id="A-100",
        first_name="Asha",
        last_name="Rao",
        date_of_birth=date(1980, 5, 12),
        gender="female",
    )
    patient_b = patient_a.model_copy(
        update={"source_patient_id": "A-101"}
    )
    source_a_id = ingest_source_patients(
        db,
        "hospital_a",
        [patient_a],
    )["source_records"][0]["source_record_id"]
    source_b_id = ingest_source_patients(
        db,
        "hospital_a",
        [patient_b],
    )["source_records"][0]["source_record_id"]

    with pytest.raises(ValueError, match="different source systems"):
        apply_reviewed_identity_decision(
            db,
            source_a_id,
            source_b_id,
            "MATCH",
        )

    db.rollback()
    assert db.query(ConcordPatient).count() == 2


def test_duplicate_source_ids_in_one_batch_are_rejected(db):
    patient = CommonPatient(
        source_patient_id="A-100",
        first_name="Asha",
        last_name="Rao",
        date_of_birth=date(1980, 5, 12),
        gender="female",
    )
    with pytest.raises(ValueError, match="Duplicate source_patient_id"):
        ingest_source_patients(
            db,
            "hospital_a",
            [patient, patient],
        )
    assert db.query(ConcordPatient).count() == 0


def test_hospital_a_patients_without_birth_dates_are_ingested(db):
    patients = validate_hospital_a_records(
        normalize_hospital_a(load_hospital_a())
    )
    patient = next(
        item for item in patients if item.date_of_birth is None
    )

    result = ingest_source_patients(db, "hospital_a", [patient])
    concord_patient = db.get(
        ConcordPatient,
        result["source_records"][0]["concord_patient_id"],
    )

    assert result["imported_count"] == 1
    assert concord_patient.date_of_birth is None


def test_complete_hospital_datasets_import_with_valid_source_mappings(db):
    patients_a = validate_hospital_a_records(
        normalize_hospital_a(load_hospital_a())
    )
    patients_b = validate_hospital_b_records(
        normalize_hospital_b(load_hospital_b())
    )

    result_a = ingest_source_patients(db, "hospital_a", patients_a)
    result_b = ingest_source_patients(db, "hospital_b", patients_b)

    assert result_a["imported_count"] == 480
    assert result_b["imported_count"] == 480
    assert result_a["existing_count"] == result_b["existing_count"] == 0
    assert db.query(PatientSource).count() == 960
    assert db.query(ConcordPatient).count() == 960
    assert (
        db.query(PatientSource)
        .filter(PatientSource.source_system == "hospital_a")
        .count()
        == 480
    )
    assert (
        db.query(PatientSource)
        .filter(PatientSource.source_system == "hospital_b")
        .count()
        == 480
    )
    assert db.query(ConcordPatient).filter(
        ConcordPatient.date_of_birth.is_(None)
    ).count() == 60

def test_identity_merge_rolls_back_after_mid_transaction_failure(db, monkeypatch):
    shared = {
        "first_name": "Asha",
        "last_name": "Rao",
        "date_of_birth": date(1980, 5, 12),
        "gender": "female",
        "phone": "5551234567",
    }

    patient_a = CommonPatient(
        source_patient_id="A-ROLLBACK",
        **shared,
        medications=[CommonMedication(medication="Medicine A")],
    )

    patient_b = CommonPatient(
        source_patient_id="B-ROLLBACK",
        **shared,
        email="asha@example.test",
        conditions=[CommonCondition(diagnosis="Condition B")],
        observations=[CommonObservation(test="Lab B", value=4.2)],
        vital_signs=[VitalSigns(heart_rate=70)],
        procedures=[CommonProcedure(procedure="Procedure B")],
        allergies=[CommonAllergy(allergen="Allergen B")],
        encounters=[CommonEncounter(type="outpatient", status="finished")],
    )

    imported_a = ingest_source_patients(db, "hospital_a", [patient_a])
    imported_b = ingest_source_patients(db, "hospital_b", [patient_b])

    source_a_id = imported_a["source_records"][0]["source_record_id"]
    source_b_id = imported_b["source_records"][0]["source_record_id"]

    source_a = db.get(PatientSource, source_a_id)
    source_b = db.get(PatientSource, source_b_id)

    canonical_id = source_a.concord_patient_id
    duplicate_id = source_b.concord_patient_id

    def fail_delete(instance):
        raise RuntimeError("Simulated failure during patient deletion")

    monkeypatch.setattr(db, "delete", fail_delete)

    with pytest.raises(RuntimeError, match="Simulated failure"):
        apply_reviewed_identity_decision(
            db,
            source_a_id,
            source_b_id,
            "MATCH",
        )

    db.rollback()
    db.expire_all()

    # Both original patient identities must still exist.
    assert db.get(ConcordPatient, canonical_id) is not None
    assert db.get(ConcordPatient, duplicate_id) is not None

    # Both source records must retain their original patient IDs.
    restored_a = db.get(PatientSource, source_a_id)
    restored_b = db.get(PatientSource, source_b_id)

    assert restored_a.concord_patient_id == canonical_id
    assert restored_b.concord_patient_id == duplicate_id

    # Demographic changes must also have been rolled back.
    assert db.get(ConcordPatient, canonical_id).email is None
    assert db.get(ConcordPatient, duplicate_id).email == "asha@example.test"

    # All seven clinical record types must remain linked
    # to the original duplicate patient.
    for model in CLINICAL_MODELS:
     expected_patient_id = (
        canonical_id if model is Medication else duplicate_id
    )

    assert (
        db.query(model)
        .filter(model.concord_patient_id == expected_patient_id)
        .count()
        == 1
    )