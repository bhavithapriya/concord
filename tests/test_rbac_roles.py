"""Role-based access control tests for all four Concord roles."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.base import Base
from app.core.database import get_db
from app.core.password import hash_password
from app.core.security import create_access_token
from app.main import app
from app.models.user import User


@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kwargs):
    return "JSON"


ROLES = (
    "Administrator",
    "Clinical Reviewer",
    "Interoperability Operator",
    "Auditor",
)
ALL_ROLES = frozenset(ROLES)
CLINICAL_ROLES = frozenset(("Administrator", "Clinical Reviewer"))
OPERATOR_ROLES = frozenset(("Administrator", "Interoperability Operator"))
REVEAL_ROLES = frozenset(
    ("Administrator", "Clinical Reviewer", "Interoperability Operator")
)


@pytest.fixture()
def rbac_client():
    engine = create_engine("sqlite+pysqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    users = {
        "Administrator": User(id=str(uuid4()), email="admin@concord.local", hashed_password=hash_password("Pass1234!"), is_active=True, is_admin=True, role="Administrator"),
        "Clinical Reviewer": User(id=str(uuid4()), email="reviewer@concord.local", hashed_password=hash_password("Pass1234!"), is_active=True, is_admin=False, role="Clinical Reviewer"),
        "Interoperability Operator": User(id=str(uuid4()), email="operator@concord.local", hashed_password=hash_password("Pass1234!"), is_active=True, is_admin=False, role="Interoperability Operator"),
        "Auditor": User(id=str(uuid4()), email="auditor@concord.local", hashed_password=hash_password("Pass1234!"), is_active=True, is_admin=False, role="Auditor"),
        "Unrecognized": User(id=str(uuid4()), email="invalid-role@concord.local", hashed_password=hash_password("Pass1234!"), is_active=True, is_admin=False, role="Superuser"),
    }
    db.add_all(users.values())
    db.commit()
    tokens = {
        role: create_access_token({"sub": u.id, "tv": u.token_version})
        for role, u in users.items()
    }
    db.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, tokens
    app.dependency_overrides.clear()


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_auth_me_returns_all_four_roles(rbac_client):
    client, tokens = rbac_client
    for role in ROLES:
        token = tokens[role]
        resp = client.get("/api/v1/auth/me", headers=_headers(token))
        assert resp.status_code == 200
        assert resp.json()["role"] == role


def test_audit_endpoint_allows_admin_and_auditor_and_blocks_others(rbac_client):
    client, tokens = rbac_client
    assert client.get("/api/v1/audit/", headers=_headers(tokens["Administrator"])).status_code == 200
    assert client.get("/api/v1/audit/", headers=_headers(tokens["Auditor"])).status_code == 200
    assert client.get("/api/v1/audit/", headers=_headers(tokens["Clinical Reviewer"])).status_code == 403
    assert client.get("/api/v1/audit/", headers=_headers(tokens["Interoperability Operator"])).status_code == 403


def test_reviews_decision_blocks_operator_and_auditor_with_403(rbac_client):
    client, tokens = rbac_client
    fake_id = str(uuid4())
    payload = {"human_decision": "MATCH"}
    assert client.post(f"/api/v1/reviews/{fake_id}/decision", json=payload, headers=_headers(tokens["Interoperability Operator"])).status_code == 403
    assert client.post(f"/api/v1/reviews/{fake_id}/decision", json=payload, headers=_headers(tokens["Auditor"])).status_code == 403


def test_fhir_convert_blocks_reviewer_and_auditor_with_403(rbac_client):
    client, tokens = rbac_client
    fake_id = str(uuid4())
    assert client.post(f"/api/v1/fhir/convert/{fake_id}", headers=_headers(tokens["Clinical Reviewer"])).status_code == 403
    assert client.post(f"/api/v1/fhir/convert/{fake_id}", headers=_headers(tokens["Auditor"])).status_code == 403


def test_settings_thresholds_put_allows_only_administrator(rbac_client):
    client, tokens = rbac_client
    payload = {"match": 0.85, "reject": 0.50, "term": 0.90, "note": "RBAC test"}
    assert client.put("/api/v1/settings/thresholds", json=payload, headers=_headers(tokens["Administrator"])).status_code == 200
    for role in ("Clinical Reviewer", "Interoperability Operator", "Auditor"):
        assert client.put("/api/v1/settings/thresholds", json=payload, headers=_headers(tokens[role])).status_code == 403


@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        ("Administrator", 200),
        ("Clinical Reviewer", 403),
        ("Interoperability Operator", 200),
        ("Auditor", 403),
    ],
)
def test_ingestion_endpoint_matches_role_permissions(
    rbac_client,
    monkeypatch,
    role,
    expected_status,
):
    client, tokens = rbac_client
    response = {
        "dataset_name": "sample.csv",
        "source_system": "Hospital A",
        "total_records_received": 0,
        "source_rows_received": 0,
        "processed_records": 0,
        "skipped_records": 0,
        "rejected_records": 0,
        "validation_warnings": [],
        "errors": [],
        "records": [],
        "clinical_records_saved": {},
    }
    monkeypatch.setattr(
        "app.api.v1.ingestion.ingest_upload",
        lambda *args, **kwargs: response,
    )

    result = client.post(
        "/api/v1/ingestion/",
        headers=_headers(tokens[role]),
        data={"source_system": "Hospital A"},
        files={"file": ("sample.csv", b"sample", "text/csv")},
    )

    assert result.status_code == expected_status


def test_unknown_database_role_is_rejected(rbac_client):
    client, tokens = rbac_client
    headers = _headers(tokens["Unrecognized"])

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 403
    assert client.get("/api/v1/audit/", headers=headers).status_code == 403
    assert client.post(
        "/api/v1/auth/login",
        data={"username": "invalid-role@concord.local", "password": "Pass1234!"},
    ).status_code == 403


def test_registered_endpoint_role_matrix(rbac_client, monkeypatch):
    from app.core.reveal import revoke_reveal

    client, tokens = rbac_client
    patient_id = str(uuid4())
    review_id = str(uuid4())
    matching_body = {
        "patient_a_id": str(uuid4()),
        "patient_b_id": str(uuid4()),
    }
    patient_body = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "gender": "Female",
    }
    feedback_body = {"feedback_type": "correction", "feedback_text": "Verify source"}
    thresholds_body = {
        "match": 0.85,
        "reject": 0.50,
        "term": 0.90,
        "note": "Role matrix test",
    }
    ingestion_response = {
        "dataset_name": "sample.csv",
        "source_system": "Hospital A",
        "total_records_received": 0,
        "source_rows_received": 0,
        "processed_records": 0,
        "skipped_records": 0,
        "rejected_records": 0,
        "validation_warnings": [],
        "errors": [],
        "records": [],
        "clinical_records_saved": {},
    }
    dashboard_response = {
        "patients": {"total": 0},
        "sources": {"total": 0, "by_hospital": {}},
        "matching": {"total": 0, "by_decision": {}},
        "reviews": {
            "pending": 0,
            "completed": 0,
            "human_match": 0,
            "human_no_match": 0,
        },
        "feedback": {"total": 0},
        "clinical_records": {
            "encounters": 0,
            "conditions": 0,
            "medications": 0,
            "observations": 0,
            "procedures": 0,
            "allergies": 0,
            "total": 0,
        },
        "fhir": {
            "server": "HAPI FHIR R4",
            "status": "unavailable",
            "total_resources": 0,
            "resource_counts": {},
            "errors": {},
        },
    }
    monkeypatch.setattr(
        "app.api.v1.dashboard.get_dashboard_summary",
        lambda db: dashboard_response,
    )
    monkeypatch.setattr("app.api.v1.health.test_database_connection", lambda: True)
    monkeypatch.setattr("app.api.v1.health.get_resource_count", lambda _: 0)
    monkeypatch.setattr(
        "app.api.v1.ingestion.ingest_upload",
        lambda *args, **kwargs: ingestion_response,
    )

    endpoints = [
        ("GET", "/api/v1/health", ALL_ROLES, {}),
        ("GET", "/api/v1/health/db", OPERATOR_ROLES, {}),
        (
            "GET",
            "/api/v1/health/system",
            frozenset(("Administrator", "Interoperability Operator", "Auditor")),
            {},
        ),
        ("GET", "/api/v1/auth/me", ALL_ROLES, {}),
        ("GET", "/api/v1/patients/", ALL_ROLES, {}),
        ("GET", f"/api/v1/patients/{patient_id}", ALL_ROLES, {}),
        (
            "GET",
            "/api/v1/patients/sources/list",
            REVEAL_ROLES,
            {},
        ),
        (
            "POST",
            "/api/v1/patients/reveal",
            REVEAL_ROLES,
            {
                "json": {
                    "patient_id": patient_id,
                    "reason": "Identity verification",
                    "duration_minutes": 5,
                }
            },
        ),
        (
            "POST",
            "/api/v1/patients/reveal/hide",
            REVEAL_ROLES,
            {"json": {"patient_id": patient_id}},
        ),
        (
            "POST",
            "/api/v1/patients/hide",
            REVEAL_ROLES,
            {"json": {"patient_id": patient_id}},
        ),
        (
            "GET",
            f"/api/v1/patients/reveal/status?patient_id={patient_id}",
            REVEAL_ROLES,
            {},
        ),
        (
            "POST",
            "/api/v1/patients/",
            CLINICAL_ROLES,
            {"json": patient_body},
        ),
        (
            "PUT",
            f"/api/v1/patients/{patient_id}",
            CLINICAL_ROLES,
            {"json": {"phone": "555-0101"}},
        ),
        (
            "DELETE",
            f"/api/v1/patients/{patient_id}",
            frozenset(("Administrator",)),
            {},
        ),
        (
            "POST",
            "/api/v1/matching/run",
            frozenset(("Administrator", "Clinical Reviewer", "Interoperability Operator")),
            {"json": matching_body},
        ),
        (
            "POST",
            "/api/v1/matching/test-result",
            frozenset(("Administrator",)),
            {"json": matching_body},
        ),
        (
            "GET",
            "/api/v1/reviews/pending",
            CLINICAL_ROLES,
            {},
        ),
        (
            "POST",
            f"/api/v1/reviews/{review_id}/feedback",
            CLINICAL_ROLES,
            {"json": feedback_body},
        ),
        (
            "GET",
            f"/api/v1/reviews/{review_id}/feedback",
            CLINICAL_ROLES,
            {},
        ),
        (
            "POST",
            f"/api/v1/reviews/{review_id}/decision",
            CLINICAL_ROLES,
            {"json": {"human_decision": "MATCH"}},
        ),
        (
            "POST",
            f"/api/v1/fhir/convert/{patient_id}",
            OPERATOR_ROLES,
            {},
        ),
        (
            "POST",
            "/api/v1/ingestion/",
            OPERATOR_ROLES,
            {
                "data": {"source_system": "Hospital A"},
                "files": {"file": ("sample.csv", b"sample", "text/csv")},
            },
        ),
        ("GET", "/api/v1/dashboard/summary", ALL_ROLES, {}),
        (
            "GET",
            "/api/v1/audit/",
            frozenset(("Administrator", "Auditor")),
            {},
        ),
        (
            "GET",
            "/api/v1/audit/verify",
            frozenset(("Administrator", "Auditor")),
            {},
        ),
        ("GET", "/api/v1/settings/thresholds", ALL_ROLES, {}),
        (
            "PUT",
            "/api/v1/settings/thresholds",
            frozenset(("Administrator",)),
            {"json": thresholds_body},
        ),
    ]

    try:
        for method, path, allowed_roles, request_args in endpoints:
            for role in ROLES:
                response = client.request(
                    method,
                    path,
                    headers=_headers(tokens[role]),
                    **request_args,
                )
                if role in allowed_roles:
                    assert response.status_code not in (401, 403), (
                        f"{role} unexpectedly denied {method} {path}: "
                        f"{response.status_code} {response.text}"
                    )
                else:
                    assert response.status_code == 403, (
                        f"{role} unexpectedly accessed {method} {path}: "
                        f"{response.status_code} {response.text}"
                    )
    finally:
        revoke_reveal()
