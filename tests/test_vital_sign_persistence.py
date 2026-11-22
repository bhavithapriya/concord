from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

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
from app.services.clinical_repository import save_clinical_records
from app.services.data_ingestion import (
    load_hospital_a,
    load_hospital_b,
    normalize_hospital_a,
    normalize_hospital_b,
    validate_hospital_a_records,
    validate_hospital_b_records,
)
from app.services.fhir_service import patient_model_to_common
from app.core.base import Base
from fhir.observation_transformer import common_patient_to_fhir_observations


@pytest.fixture
def db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    tables = [
        ConcordPatient.__table__,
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


@pytest.mark.parametrize("hospital", ["A", "B"])
def test_vitals_survive_ingestion_persistence_and_fhir_conversion(db, hospital):
    if hospital == "A":
        records = validate_hospital_a_records(
            normalize_hospital_a(load_hospital_a())
        )
    else:
        records = validate_hospital_b_records(
            normalize_hospital_b(load_hospital_b())
        )

    source_patient = next(
        patient for patient in records if patient.vital_signs
    )
    concord_patient = ConcordPatient(
        concord_patient_id=uuid4(),
        first_name=source_patient.first_name,
        last_name=source_patient.last_name,
        middle_name=source_patient.middle_name,
        date_of_birth=source_patient.date_of_birth,
        gender=source_patient.gender,
        phone=source_patient.phone,
        email=source_patient.email,
        address=source_patient.address,
        postal_code=source_patient.postal_code,
        marital_status=source_patient.marital_status,
    )
    db.add(concord_patient)
    db.commit()

    save_clinical_records(
        db,
        source_patient,
        concord_patient.concord_patient_id,
    )
    persisted_vitals = (
        db.query(VitalSign)
        .filter(
            VitalSign.concord_patient_id
            == concord_patient.concord_patient_id
        )
        .all()
    )
    assert len(persisted_vitals) == len(source_patient.vital_signs)

    resolved_patient = patient_model_to_common(concord_patient, db)
    assert resolved_patient.concord_patient_id == str(
        concord_patient.concord_patient_id
    )
    assert len(resolved_patient.vital_signs) == len(source_patient.vital_signs)

    fhir_observations = common_patient_to_fhir_observations(resolved_patient)
    blood_pressure = next(
        item
        for item in fhir_observations
        if item.get("code", {}).get("coding", [{}])[0].get("code") == "85354-9"
    )
    assert blood_pressure["subject"]["reference"] == (
        f"Patient/{concord_patient.concord_patient_id}"
    )
    assert {
        component["code"]["coding"][0]["code"]
        for component in blood_pressure["component"]
    } == {"8480-6", "8462-4"}
    assert any(
        item.get("code", {}).get("coding", [{}])[0].get("code") == "8867-4"
        for item in fhir_observations
    )


def test_incomplete_vitals_are_safe_and_empty_rows_are_not_persisted(db):
    from app.schemas.common_patient import (
        CommonPatient,
        Encounter as CommonEncounter,
        VitalSigns,
    )

    patient = CommonPatient(
        source_patient_id="HOSP-TEST-1",
        first_name="Test",
        last_name="Patient",
        gender="unknown",
        encounters=[CommonEncounter(type="outpatient", status="unknown")],
        vital_signs=[
            VitalSigns(),
            VitalSigns(blood_pressure="invalid", heart_rate=72),
        ],
    )
    concord_patient = ConcordPatient(
        concord_patient_id=uuid4(),
        first_name="Test",
        last_name="Patient",
        date_of_birth=date(2000, 1, 1),
        gender="unknown",
    )
    db.add(concord_patient)
    db.commit()

    save_clinical_records(db, patient, concord_patient.concord_patient_id)
    stored = db.query(VitalSign).all()
    assert len(stored) == 1
    undated_encounter = (
        db.query(Encounter)
        .filter(
            Encounter.concord_patient_id
            == concord_patient.concord_patient_id
        )
        .one()
    )
    assert undated_encounter.encounter_date is None

    resolved_patient = patient_model_to_common(concord_patient, db)
    observations = common_patient_to_fhir_observations(resolved_patient)
    assert len(observations) == 1
    assert observations[0]["id"].startswith(
        f"{concord_patient.concord_patient_id}-vital-"
    )


def test_vital_units_survive_persistence_and_fhir_conversion(db):
    from app.schemas.common_patient import CommonPatient, VitalSigns

    patient = CommonPatient(
        source_patient_id="HOSP-TEST-2",
        first_name="Test",
        last_name="Patient",
        gender="unknown",
        vital_signs=[
            VitalSigns(weight=68, weight_unit="kg", height=170, height_unit="cm")
        ],
    )
    concord_patient = ConcordPatient(
        concord_patient_id=uuid4(),
        first_name="Test",
        last_name="Patient",
        date_of_birth=None,
        gender="unknown",
    )
    db.add(concord_patient)
    db.commit()

    save_clinical_records(db, patient, concord_patient.concord_patient_id)
    resolved_patient = patient_model_to_common(concord_patient, db)
    fhir_observations = common_patient_to_fhir_observations(resolved_patient)

    weight = next(
        item
        for item in fhir_observations
        if item["code"]["coding"][0]["code"] == "29463-7"
    )
    height = next(
        item
        for item in fhir_observations
        if item["code"]["coding"][0]["code"] == "8302-2"
    )
    assert weight["valueQuantity"]["unit"] == "kg"
    assert weight["valueQuantity"]["code"] == "kg"
    assert height["valueQuantity"]["unit"] == "cm"
    assert height["valueQuantity"]["code"] == "cm"
