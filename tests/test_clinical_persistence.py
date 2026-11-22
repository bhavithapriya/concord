from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, func, select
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
from app.schemas.common_patient import CommonPatient
from app.services.clinical_repository import save_clinical_records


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


def _patient(**overrides) -> CommonPatient:
    fields = {
        "source_patient_id": "SYN-001",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "date_of_birth": date(1815, 12, 10),
        "gender": "female",
    }
    fields.update(overrides)
    return CommonPatient.model_validate(fields)


def _persist_patient(db: Session):
    patient = ConcordPatient(
        first_name="Ada",
        last_name="Lovelace",
        date_of_birth=date(1815, 12, 10),
        gender="female",
    )
    db.add(patient)
    db.flush()
    return patient


def test_persists_multiple_clinical_resources_and_vitals(db: Session):
    patient = _persist_patient(db)
    common = _patient(
        encounters=[
            {"type": "outpatient", "encounter_date": date(2026, 1, 1)},
            {"type": "inpatient", "encounter_date": date(2026, 1, 2)},
        ],
        conditions=[
            {"diagnosis": "Condition A"},
            {"diagnosis": "Condition B"},
        ],
        medications=[
            {"medication": "Medication A"},
            {"medication": "Medication B"},
        ],
        observations=[
            {"test": "Observation A", "value": 1.0},
            {"test": "Observation B", "value": 2.0},
        ],
        procedures=[
            {"procedure": "Procedure A"},
            {"procedure": "Procedure B"},
        ],
        allergies=[
            {"allergen": "Allergen A"},
            {"allergen": "Allergen B"},
        ],
        vital_signs=[
            {"blood_pressure": "120/80", "heart_rate": 70},
        ],
    )

    result = save_clinical_records(db, common, patient.concord_patient_id)
    db.flush()

    assert result.rejected == []
    assert result.saved == {
        "encounters": 2,
        "conditions": 2,
        "medications": 2,
        "observations": 2,
        "procedures": 2,
        "allergies": 2,
        "vital_signs": 1,
    }
    for model, count in (
        (Encounter, 2),
        (Condition, 2),
        (Medication, 2),
        (Observation, 2),
        (VitalSign, 1),
        (Procedure, 2),
        (Allergy, 2),
    ):
        assert db.scalar(select(func.count()).select_from(model)) == count

    vital = db.scalar(select(VitalSign))
    assert vital.blood_pressure == "120/80"
    assert vital.heart_rate == 70


def test_skips_empty_and_rejects_clinical_records_missing_required_fields(db: Session):
    patient = _persist_patient(db)
    common = _patient(
        encounters=[
            {},
            {"type": "outpatient", "reason": "date missing"},
        ],
        conditions=[{}, {"code": "X"}],
        medications=[{"medication": " "}],
        observations=[{"value": 2.0}],
        procedures=[{"status": "completed"}],
        allergies=[{"reaction": "unspecified"}],
        vital_signs=[{"blood_pressure": "invalid"}],
    )

    result = save_clinical_records(db, common, patient.concord_patient_id)
    db.flush()

    assert result.saved["encounters"] == 1
    assert result.saved["conditions"] == 0
    assert result.saved["medications"] == 0
    assert result.saved["observations"] == 0
    assert result.saved["procedures"] == 0
    assert result.saved["allergies"] == 0
    assert result.saved["vital_signs"] == 1
    assert len(result.rejected) == 5
    assert db.scalar(select(func.count()).select_from(Encounter)) == 1


def test_repository_does_not_commit_and_empty_lists_are_safe(db: Session):
    patient = _persist_patient(db)
    result = save_clinical_records(db, _patient(), patient.concord_patient_id)
    assert result.rejected == []
    db.rollback()

    assert db.scalar(select(func.count()).select_from(ConcordPatient)) == 0
