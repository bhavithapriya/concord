from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.core.base import Base
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.clinical import (
    Encounter,
    Condition,
    Medication,
    Observation,
    Procedure,
    Allergy,
    VitalSign,
)
from app.services.patient_mapper import db_patient_to_common_patient


@pytest.fixture
def db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    event.listen(
        engine,
        "connect",
        lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"),
    )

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


def create_patient_and_source(db):
    patient = ConcordPatient(
        first_name="Ada",
        last_name="Lovelace",
        date_of_birth=date(1815, 12, 10),
        gender="female",
        phone="9876543210",
        email="ada@example.com",
        address="London",
        postal_code="12345",
        marital_status="single",
    )

    db.add(patient)
    db.flush()

    source = PatientSource(
        concord_patient_id=patient.concord_patient_id,
        source_system="Hospital_A",
        source_patient_id="HOSP-A-001",
    )

    db.add(source)
    db.flush()

    return patient, source


def test_maps_patient_identity_and_demographics(db):
    patient, source = create_patient_and_source(db)

    result = db_patient_to_common_patient(db, source)

    assert result.source_patient_id == "HOSP-A-001"
    assert result.concord_patient_id == str(patient.concord_patient_id)

    assert result.first_name == "Ada"
    assert result.last_name == "Lovelace"
    assert result.date_of_birth == date(1815, 12, 10)
    assert result.gender == "female"
    assert result.phone == "9876543210"
    assert result.email == "ada@example.com"
    assert result.address == "London"
    assert result.postal_code == "12345"
    assert result.marital_status == "single"


def test_maps_all_clinical_resources(db):
    patient, source = create_patient_and_source(db)
    patient_id = patient.concord_patient_id

    db.add_all([
        Encounter(
            concord_patient_id=patient_id,
            encounter_type="outpatient",
            encounter_date=date(2026, 1, 10),
            reason="Regular checkup",
            status="completed",
        ),
        Condition(
            concord_patient_id=patient_id,
            diagnosis="Hypertension",
            code="I10",
            description="High blood pressure",
            status="active",
            onset_date=date(2025, 1, 1),
        ),
        Medication(
            concord_patient_id=patient_id,
            medication="Amlodipine",
            code="MED001",
            dose="5",
            unit="mg",
            route="oral",
            frequency="daily",
            status="active",
        ),
        Observation(
            concord_patient_id=patient_id,
            test="Blood pressure systolic",
            code="BP-SYS",
            value=120,
            unit="mmHg",
            reference_range="90-120",
            observation_date=date(2026, 1, 10),
        ),
        VitalSign(
            concord_patient_id=patient_id,
            blood_pressure="120/80",
            heart_rate=72,
            weight=68,
            weight_unit="kg",
            height=170,
            height_unit="cm",
            vital_date=date(2026, 1, 10),
        ),
        Procedure(
            concord_patient_id=patient_id,
            procedure="ECG",
            code="PROC001",
            procedure_date=date(2026, 1, 10),
            status="completed",
        ),
        Allergy(
            concord_patient_id=patient_id,
            allergen="Penicillin",
            reaction="Rash",
            severity="moderate",
            status="active",
        ),
    ])

    db.flush()

    result = db_patient_to_common_patient(db, source)

    assert len(result.encounters) == 1
    assert result.encounters[0].type == "outpatient"
    assert result.encounters[0].reason == "Regular checkup"

    assert len(result.conditions) == 1
    assert result.conditions[0].diagnosis == "Hypertension"
    assert result.conditions[0].code == "I10"

    assert len(result.medications) == 1
    assert result.medications[0].medication == "Amlodipine"
    assert result.medications[0].dose == "5"

    assert len(result.observations) == 1
    assert result.observations[0].test == "Blood pressure systolic"
    assert result.observations[0].value == 120
    assert len(result.vital_signs) == 1
    assert result.vital_signs[0].blood_pressure == "120/80"
    assert result.vital_signs[0].weight_unit == "kg"
    assert result.vital_signs[0].height_unit == "cm"

    assert len(result.procedures) == 1
    assert result.procedures[0].procedure == "ECG"

    assert len(result.allergies) == 1
    assert result.allergies[0].allergen == "Penicillin"


def test_empty_clinical_records_return_empty_lists(db):
    _, source = create_patient_and_source(db)

    result = db_patient_to_common_patient(db, source)

    assert result.encounters == []
    assert result.conditions == []
    assert result.medications == []
    assert result.observations == []
    assert result.procedures == []
    assert result.allergies == []
    assert result.vital_signs == []


def test_missing_concord_patient_raises_lookup_error(db):
    source = PatientSource(
        concord_patient_id=uuid4(),
        source_system="Hospital_A",
        source_patient_id="HOSP-A-999",
    )

    with pytest.raises(
        LookupError,
        match="Associated Concord patient not found.",
    ):
        db_patient_to_common_patient(db, source)
