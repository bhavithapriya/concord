import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from fastapi import Depends
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.base import Base
from app.core.database import get_db
from app.core.security import get_current_active_user
from app.main import app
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
from app.schemas.common_patient import CommonPatient


TABLES = [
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


@pytest.fixture
def api_client():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(
        engine,
        "connect",
        lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"),
    )
    Base.metadata.create_all(engine, tables=TABLES)
    factory = lambda: Session(engine)

    def override_get_db():
        with factory() as session:
            yield session

    def override_authenticated_user(db: Session = Depends(get_db)):
        db.execute(select(1))
        return SimpleNamespace(
            is_active=True,
            is_admin=False,
            role="Interoperability Operator",
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_active_user] = override_authenticated_user
    client = TestClient(app, raise_server_exceptions=True)
    try:
        yield client, factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _hospital_a_csv(
    rows: str = (
        "A-001,Ada,Lovelace,10/12/1815,F,E-1,Outpatient,01/01/2026\n"
        "A-001,Ada,Lovelace,10/12/1815,F,E-2,Inpatient,02/01/2026\n"
    ),
) -> bytes:
    return (
        "Patient_ID,First_Name,Last_Name,DOB,Gender,Encounter_ID,"
        "Encounter_Type,Encounter_Date\n"
        + rows
    ).encode()


def _upload_a(client: TestClient, content: bytes | None = None):
    return client.post(
        "/api/v1/ingestion/",
        data={"source_system": "Hospital A"},
        files={
            "file": (
                "hospital_a.csv",
                content or _hospital_a_csv(),
                "text/csv",
            )
        },
    )


def _hospital_b_record(source_id: str = "B-001") -> dict:
    return {
        "MRN": source_id,
        "patient": {
            "firstName": "Ada",
            "lastName": "Lovelace",
            "middleInitial": None,
            "birthDate": "1815-12-10",
            "sex": "Female",
            "contact": {},
            "location": {},
            "maritalStatus": None,
        },
        "encounters": [{"type": "Outpatient", "date": "2026-01-01"}],
        "conditions": [{"description": "Condition", "code": "C-1"}],
        "medications": [{"name": "Medication"}],
        "observations": [{"name": "Glucose", "value": 4.5}],
        "vitals": [{"bloodPressure": "120/80", "heartRate": 70}],
        "procedures": [{"name": "Procedure"}],
        "allergies": [{"allergen": "Latex"}],
    }


def _upload_b(client: TestClient, records: list[dict] | None = None):
    return client.post(
        "/api/v1/ingestion/",
        data={"source_system": "Hospital B"},
        files={
            "file": (
                "hospital_b.json",
                json.dumps(records or [_hospital_b_record()]),
                "application/json",
            )
        },
    )


def test_hospital_a_ingestion_groups_encounters_and_returns_source_uuid(api_client):
    client, factory = api_client

    response = _upload_a(client)

    assert response.status_code == 200
    body = response.json()
    assert body["dataset_name"] == "hospital_a.csv"
    assert body["source_system"] == "Hospital A"
    assert body["total_records_received"] == 1
    assert body["source_rows_received"] == 2
    assert body["processed_records"] == 1
    assert body["rejected_records"] == 0
    assert body["clinical_records_saved"]["encounters"] == 2
    assert body["records"][0]["source_patient_id"] == "A-001"
    assert len(body["records"][0]["source_record_id"]) == 36

    with factory() as db:
        assert db.scalar(select(func.count()).select_from(ConcordPatient)) == 1
        assert db.scalar(select(func.count()).select_from(PatientSource)) == 1
        assert db.scalar(select(func.count()).select_from(Encounter)) == 2
        source = db.scalar(select(PatientSource))
        assert source.source_patient_id == "A-001"
        assert str(source.concord_patient_id) == body["records"][0]["concord_patient_id"]

    repeated = _upload_a(client)
    assert repeated.status_code == 200
    assert repeated.json()["processed_records"] == 0
    assert repeated.json()["skipped_records"] == 1
    assert repeated.json()["rejected_records"] == 0
    assert repeated.json()["errors"] == []


def test_hospital_b_persists_all_supported_resources_and_vitals(api_client):
    client, factory = api_client
    record = _hospital_b_record()
    record["observations"].append({"name": "Invalid result", "value": "not numeric"})

    response = _upload_b(client, [record])

    assert response.status_code == 200
    body = response.json()
    assert body["processed_records"] == 1
    assert body["rejected_records"] == 0
    assert body["clinical_records_saved"] == {
        "encounters": 1,
        "conditions": 1,
        "medications": 1,
        "observations": 1,
        "vital_signs": 1,
        "procedures": 1,
        "allergies": 1,
    }
    assert any(
        issue["field"] == "observations.value"
        for issue in body["validation_warnings"]
    )
    with factory() as db:
        for model in (
            Encounter,
            Condition,
            Medication,
            Procedure,
            Allergy,
        ):
            assert db.scalar(select(func.count()).select_from(model)) == 1
        assert db.scalar(select(func.count()).select_from(Observation)) == 1


def test_repository_synthetic_hospital_files_use_existing_formats(api_client):
    client, factory = api_client
    data_dir = Path(__file__).resolve().parents[1] / "data" / "synthetic"
    hospital_a = _upload_a(client, (data_dir / "hospital_a.csv").read_bytes())
    hospital_b_records = json.loads(
        (data_dir / "hospital_b.json").read_text(encoding="utf-8-sig")
    )
    hospital_b = _upload_b(client, hospital_b_records)

    assert hospital_a.status_code == 200
    assert hospital_a.json()["source_rows_received"] > hospital_a.json()["total_records_received"]
    assert hospital_a.json()["processed_records"] + hospital_a.json()["rejected_records"] == hospital_a.json()["total_records_received"]
    assert hospital_b.status_code == 200
    assert hospital_b.json()["source_rows_received"] == hospital_b.json()["total_records_received"]
    assert hospital_b.json()["processed_records"] == len(hospital_b_records)
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(ConcordPatient)) == (
            hospital_a.json()["processed_records"] + len(hospital_b_records)
        )
        assert db.scalar(select(func.count()).select_from(PatientSource)) == (
            hospital_a.json()["processed_records"] + len(hospital_b_records)
        )


def test_missing_patient_fields_are_reported_without_persistence(api_client):
    client, factory = api_client
    bad_csv = _hospital_a_csv(
        "A-002,,Lovelace,31/02/1815,,E-3,Outpatient,not-a-date\n"
    )

    response = _upload_a(client, bad_csv)

    assert response.status_code == 200
    body = response.json()
    assert body["processed_records"] == 0
    assert body["rejected_records"] == 1
    fields = {issue["field"] for issue in body["errors"]}
    assert {"first_name", "gender"} <= fields
    assert any(
        issue["field"] == "date_of_birth"
        for issue in body["validation_warnings"]
    )
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(ConcordPatient)) == 0
        assert db.scalar(select(func.count()).select_from(PatientSource)) == 0


def test_duplicate_hospital_b_ids_are_rejected(api_client):
    client, factory = api_client
    response = _upload_b(client, [_hospital_b_record("B-DUP"), _hospital_b_record("B-DUP")])

    assert response.status_code == 200
    assert response.json()["processed_records"] == 0
    assert response.json()["rejected_records"] == 2
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(ConcordPatient)) == 0


def test_similar_cross_hospital_demographics_never_auto_merge(api_client):
    client, factory = api_client
    hospital_a = _upload_a(
        client,
        _hospital_a_csv(
            "A-SAME,Ada,Lovelace,10/12/1815,F,E-1,Outpatient,01/01/2026\n"
        ),
    )
    hospital_b = _upload_b(client, [_hospital_b_record("B-SAME")])

    assert hospital_a.status_code == 200
    assert hospital_b.status_code == 200
    a_id = hospital_a.json()["records"][0]["concord_patient_id"]
    b_id = hospital_b.json()["records"][0]["concord_patient_id"]
    assert a_id != b_id
    with factory() as db:
        assert db.scalar(select(func.count()).select_from(ConcordPatient)) == 2


def test_xlsx_is_explicitly_unsupported(api_client):
    client, _ = api_client
    response = client.post(
        "/api/v1/ingestion/",
        data={"source_system": "Hospital A"},
        files={"file": ("hospital_a.xlsx", b"not-an-xlsx", "application/octet-stream")},
    )
    assert response.status_code == 415
    assert "XLSX" in response.json()["detail"]


def test_source_system_must_match_file_extension(api_client):
    client, _ = api_client
    response = client.post(
        "/api/v1/ingestion/",
        data={"source_system": "Hospital A"},
        files={"file": ("hospital_b.json", json.dumps([_hospital_b_record()]), "application/json")},
    )

    assert response.status_code == 415
    assert "must use .csv" in response.json()["detail"]


def test_source_mapping_requires_patient_and_unique_hospital_identifier(api_client):
    _, factory = api_client

    with factory() as db:
        patient = ConcordPatient(
            first_name="Ada",
            last_name="Lovelace",
            date_of_birth=date(1815, 12, 10),
            gender="female",
        )
        db.add(patient)
        db.flush()
        db.add(
            PatientSource(
                concord_patient_id=patient.concord_patient_id,
                source_system="Hospital A",
                source_patient_id="UNIQUE-1",
            )
        )
        db.flush()
        db.add(
            PatientSource(
                concord_patient_id=patient.concord_patient_id,
                source_system="Hospital A",
                source_patient_id="UNIQUE-1",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()

    with factory() as db:
        db.add(
            PatientSource(
                concord_patient_id=uuid4(),
                source_system="Hospital A",
                source_patient_id="ORPHAN-1",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_database_failure_rolls_back_patient_source_and_clinical(
    api_client, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    from app.services import ingestion as ingestion_service

    client, factory = api_client

    def fail_after_parent_rows(db, patient: CommonPatient, patient_id):
        raise SQLAlchemyError("synthetic failure")

    monkeypatch.setattr(
        ingestion_service,
        "save_clinical_records",
        fail_after_parent_rows,
    )
    response = _upload_a(client)

    assert response.status_code == 500
    assert "rolled back" in response.json()["detail"]
    assert "synthetic failure" in caplog.text
    assert any(record.exc_info for record in caplog.records)
    assert "synthetic failure" not in response.json()["detail"]
    with factory() as db:
        for model in (ConcordPatient, PatientSource, Encounter):
            assert db.scalar(select(func.count()).select_from(model)) == 0


def test_pydantic_rejects_missing_required_identity_fields():
    with pytest.raises(ValueError):
        CommonPatient.model_validate(
            {
                "source_patient_id": " ",
                "first_name": " ",
                "last_name": "Lovelace",
                "date_of_birth": "1815-12-10",
                "gender": "female",
            }
        )
