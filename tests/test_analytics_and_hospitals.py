from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.base import Base
from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.user import User


@pytest.fixture
def ah_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    db = TestingSessionLocal()
    for email, role in [
        ("admin@concord.test", "Administrator"),
        ("reviewer@concord.test", "Clinical Reviewer"),
        ("operator@concord.test", "Interoperability Operator"),
        ("auditor@concord.test", "Auditor"),
    ]:
        db.add(
            User(
                email=email,
                hashed_password=hash_password("TestPass123!"),
                role=role,
                is_active=True,
                is_admin=(role == "Administrator"),
            )
        )
    patient = ConcordPatient(
        concord_patient_id=uuid.uuid4(),
        first_name="Kiran",
        last_name="Patel",
        gender="male",
    )
    db.add(patient)
    db.add(
        PatientSource(
            concord_patient_id=patient.concord_patient_id,
            source_system="Hospital A",
            source_patient_id="HA-1001",
        )
    )
    db.commit()
    db.close()

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _login(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "TestPass123!"},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_dashboard_summary_with_date_filters(ah_client: TestClient):
    headers = _login(ah_client, "reviewer@concord.test")
    res = ah_client.get(
        "/api/v1/dashboard/summary?start_date=2026-01-01&end_date=2026-12-31",
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["patients"]["total"] == 1
    assert body["sources"]["total"] == 1
    assert body["sources"]["by_hospital"]["Hospital A"] == 1


def test_hospitals_registry_crud_and_rbac(ah_client: TestClient):
    op_headers = _login(ah_client, "operator@concord.test")
    rev_headers = _login(ah_client, "reviewer@concord.test")

    # Reviewer cannot register a hospital
    forbidden = ah_client.post(
        "/api/v1/hospitals/",
        headers=rev_headers,
        json={"name": "Hospital A", "source_system": "Hospital A"},
    )
    assert forbidden.status_code == 403

    # Operator registers Hospital A
    created = ah_client.post(
        "/api/v1/hospitals/",
        headers=op_headers,
        json={
            "name": "Hospital A",
            "source_system": "Hospital A",
            "endpoint_url": "https://hospital-a.example/fhir",
            "status": "Registered",
        },
    )
    assert created.status_code == 201
    hosp_id = created.json()["id"]

    # List shows ingested_records_count == 1 and status == Registered
    listed = ah_client.get("/api/v1/hospitals/", headers=rev_headers)
    assert listed.status_code == 200
    rows = listed.json()
    assert len(rows) == 1
    assert rows[0]["status"] == "Registered"
    assert rows[0]["ingested_records_count"] == 1

    # Update status to Connected
    updated = ah_client.patch(
        f"/api/v1/hospitals/{hosp_id}",
        headers=op_headers,
        json={"status": "Connected"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "Connected"



def test_hospital_registry_ingestion_sync_and_counts(ah_client):
    client = ah_client
    headers = _login(client, "operator@concord.test")

    r_a = client.post(
        "/api/v1/hospitals/",
        headers=headers,
        json={
            "name": "Ramesh Hospital",
            "source_system": " hospital a ",
            "status": "Registered",
        },
    )
    assert r_a.status_code == 201
    r_b = client.post(
        "/api/v1/hospitals/",
        headers=headers,
        json={
            "name": "Apollo Hospital",
            "source_system": "hospital b",
            "status": "Registered",
        },
    )
    assert r_b.status_code == 201

    csv_a = (
        "Patient_ID,First_Name,Last_Name,DOB,Gender,Encounter_ID\n"
        "HOSP-A-1,Asha,Rao,1990-01-01,F,E-1\n"
        "HOSP-A-1,Asha,Rao,1990-01-01,F,E-2\n"
        "HOSP-A-2,Vikram,Sen,1988-02-02,M,E-3\n"
    ).encode("utf-8")
    ing_a = client.post(
        "/api/v1/ingestion/",
        headers=headers,
        files={"file": ("hospital_a.csv", csv_a, "text/csv")},
        data={"source_system": "Hospital A"},
    )
    assert ing_a.status_code == 200
    assert ing_a.json()["processed_records"] == 2

    json_b = b'[{"MRN":"HOSP-B-1","patient":{"firstName":"Neha","lastName":"Verma","dateOfBirth":"1992-03-03","sex":"F"}}]'
    ing_b = client.post(
        "/api/v1/ingestion/",
        headers=headers,
        files={"file": ("hospital_b.json", json_b, "application/json")},
        data={"source_system": "Hospital B"},
    )
    assert ing_b.status_code == 200
    assert ing_b.json()["processed_records"] == 1

    # Failed ingestion must not alter timestamp or counts
    bad_ing = client.post(
        "/api/v1/ingestion/",
        headers=headers,
        files={"file": ("bad.csv", b"Patient_ID\n", "text/csv")},
        data={"source_system": "Hospital A"},
    )
    assert bad_ing.status_code >= 400

    hospitals = {h["name"]: h for h in client.get("/api/v1/hospitals/", headers=headers).json()}
    assert hospitals["Ramesh Hospital"]["ingested_records_count"] == 3
    assert hospitals["Apollo Hospital"]["ingested_records_count"] == 1
    first_ts = hospitals["Ramesh Hospital"]["last_successful_exchange"]
    assert first_ts is not None
    assert hospitals["Apollo Hospital"]["last_successful_exchange"] is not None
    assert hospitals["Ramesh Hospital"]["status"] == "Registered"
    assert hospitals["Apollo Hospital"]["status"] == "Registered"

    # Repeated ingestion containing only duplicates updates timestamp without double-counting
    dup_a = client.post(
        "/api/v1/ingestion/",
        headers=headers,
        files={"file": ("hospital_a.csv", csv_a, "text/csv")},
        data={"source_system": "Hospital A"},
    )
    assert dup_a.status_code == 200
    assert dup_a.json()["processed_records"] == 0
    assert dup_a.json()["skipped_records"] == 2

    hospitals_after = {h["name"]: h for h in client.get("/api/v1/hospitals/", headers=headers).json()}
    assert hospitals_after["Ramesh Hospital"]["ingested_records_count"] == 3
    assert hospitals_after["Ramesh Hospital"]["last_successful_exchange"] is not None
    assert hospitals_after["Ramesh Hospital"]["status"] == "Registered"


def test_ingestion_audit_events_and_hash_chain(ah_client):
    client = ah_client
    op_headers = _login(client, "operator@concord.test")
    admin_headers = _login(client, "admin@concord.test")

    csv_a = (
        "Patient_ID,First_Name,Last_Name,DOB,Gender,Encounter_ID\n"
        "ING-AUD-1,Asha,Rao,1990-01-01,F,E-1\n"
        "ING-AUD-2,Vikram,Sen,1988-02-02,M,E-2\n"
    ).encode("utf-8")

    # 1. Successful ingestion -> 1 INGESTION_COMPLETED
    ok_res = client.post(
        "/api/v1/ingestion/",
        headers=op_headers,
        files={"file": ("hospital_a.csv", csv_a, "text/csv")},
        data={"source_system": "Hospital A"},
    )
    assert ok_res.status_code == 200

    # 2. Duplicate-only ingestion -> 1 INGESTION_DUPLICATE_ONLY
    dup_res = client.post(
        "/api/v1/ingestion/",
        headers=op_headers,
        files={"file": ("hospital_a.csv", csv_a, "text/csv")},
        data={"source_system": "Hospital A"},
    )
    assert dup_res.status_code == 200

    # 3. Failed ingestion -> 1 INGESTION_FAILED
    bad_res = client.post(
        "/api/v1/ingestion/",
        headers=op_headers,
        files={"file": ("bad.csv", b"Patient_ID\n", "text/csv")},
        data={"source_system": "Hospital A"},
    )
    assert bad_res.status_code >= 400

    events = client.get(
        "/api/v1/audit/?category=Record%20change&limit=20",
        headers=admin_headers,
    ).json()
    actions = [e["action"] for e in events]
    assert actions.count("INGESTION_COMPLETED") == 1
    assert actions.count("INGESTION_DUPLICATE_ONLY") == 1
    assert actions.count("INGESTION_FAILED") == 1

    completed_ev = next(e for e in events if e["action"] == "INGESTION_COMPLETED")
    assert completed_ev["details"]["source_system"] == "Hospital A"
    assert int(completed_ev["details"]["processed_records"]) == 2

    serialized = str(events)
    for pii in ("Asha", "Rao", "Vikram", "Sen", "1990-01-01", "1988-02-02"):
        assert pii not in serialized

    verify_res = client.get("/api/v1/audit/verify", headers=admin_headers)
    assert verify_res.status_code == 200
    assert verify_res.json()["verified"] is True
