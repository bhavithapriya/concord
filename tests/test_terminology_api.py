from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.core.base import Base
from app.core.database import get_db
from app.main import app
from app.models.clinical import Condition
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.user import User
from app.services.terminology_service import evaluate_validation_status


@pytest.fixture
def term_client():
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
        first_name="Asha",
        last_name="Rao",
        gender="female",
    )
    db.add(patient)
    db.add(
        PatientSource(
            concord_patient_id=patient.concord_patient_id,
            source_system="Hospital A",
            source_patient_id="HA-999",
        )
    )
    db.add(
        Condition(
            concord_patient_id=patient.concord_patient_id,
            diagnosis="Hypertension",
            code="LOCAL-COND-42",
            description="Local Hypertension Code",
        )
    )
    db.commit()
    db.close()

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _auth_header(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "TestPass123!"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_evaluate_validation_status_never_fabricates():
    assert (
        evaluate_validation_status(
            mapping_status="pending",
            target_system="LOINC",
            target_code="UNKNOWN-LOCAL-999",
        )
        == "unvalidated"
    )
    assert (
        evaluate_validation_status(
            mapping_status="pending",
            target_system=None,
            target_code=None,
        )
        == "unmapped"
    )
    assert (
        evaluate_validation_status(
            mapping_status="rejected",
            target_system="LOINC",
            target_code="718-7",
        )
        == "rejected"
    )


def test_terminology_crud_persistence_and_history(term_client: TestClient):
    headers = _auth_header(term_client, "reviewer@concord.test")

    # Unmapped code discovery
    unmapped_res = term_client.get("/api/v1/terminology/unmapped", headers=headers)
    assert unmapped_res.status_code == 200
    unmapped = unmapped_res.json()
    assert any(u["source_code"] == "LOCAL-COND-42" for u in unmapped)

    # Create mapping with unknown target code -> must be unvalidated
    create_res = term_client.post(
        "/api/v1/terminology/",
        headers=headers,
        json={
            "source_system": "Hospital A",
            "source_code": "LOCAL-COND-42",
            "source_display": "Local Hypertension Code",
            "domain": "Condition",
            "target_system": "ICD-10",
            "target_code": "NONEXISTENT-999",
            "target_display": "Unknown",
            "mapping_status": "pending",
            "notes": "Initial draft",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["validation_status"] == "unvalidated"
    mapping_id = created["id"]

    # Update to approved
    patch_res = term_client.patch(
        f"/api/v1/terminology/{mapping_id}",
        headers=headers,
        json={"mapping_status": "approved", "notes": "Reviewed"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["mapping_status"] == "approved"

    # Validate endpoint
    val_res = term_client.post(
        f"/api/v1/terminology/{mapping_id}/validate",
        headers=headers,
        json={"notes": "Catalog check"},
    )
    assert val_res.status_code == 200

    # History endpoint
    hist_res = term_client.get(
        f"/api/v1/terminology/{mapping_id}/history",
        headers=headers,
    )
    assert hist_res.status_code == 200
    actions = [h["action"] for h in hist_res.json()]
    assert "created" in actions
    assert "approved" in actions
    assert "validated" in actions


def test_terminology_rbac_auditor_read_only(term_client: TestClient):
    auditor_headers = _auth_header(term_client, "auditor@concord.test")
    assert term_client.get("/api/v1/terminology/", headers=auditor_headers).status_code == 200
    assert term_client.get("/api/v1/terminology/unmapped", headers=auditor_headers).status_code == 200

    post_res = term_client.post(
        "/api/v1/terminology/",
        headers=auditor_headers,
        json={
            "source_system": "Hospital A",
            "source_code": "X-1",
            "domain": "Condition",
        },
    )
    assert post_res.status_code == 403
