"""Isolated test suite for Task 13 Phase 3C: Fix T-05 (Patient Creation Response PII Exposure).

Verifies:
1. Patient creation succeeds and data is persisted unmasked in PostgreSQL/database.
2. The HTTP creation response does not expose raw PII; it adheres to the server-side masking policy (is_masked: True).
3. Patient creation does not create or imply a reveal grant.
4. Authenticated ordinary reviewer creation behavior follows masking policy.
5. Authenticated administrator creation behavior follows masking policy (no implicit reveal for admins).
6. After creation, viewing the patient chart remains masked until an explicit reveal grant is requested.
"""
import os
import sys
from datetime import date
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Allow SQLite to compile PostgreSQL JSONB as JSON during tests
@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"

# Ensure backend directory is in PYTHONPATH
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-jwt-secret-key-configured-with-at-least-32-characters-for-testing",
)

from app.core.audit import get_audit_events
from app.core.base import Base
from app.core.database import get_db
from app.core.reveal import (
    get_reveal_status,
    grant_reveal,
    is_reveal_active,
    revoke_reveal,
)
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.models.patient import ConcordPatient
from app.models.user import User

# In-memory SQLite for testing
TEST_DB_URL = "sqlite+pysqlite:///:memory:"
test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    native_datetime=True,
)
TestingSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=test_engine
)

# Create all tables on the in-memory SQLite database
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


client = TestClient(app)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def scoped_db_override():
    """Ensure get_db override and audit SessionLocal are active only during this test module."""
    import app.core.audit as _audit_mod

    prev = app.dependency_overrides.get(get_db)
    prev_audit_session = _audit_mod.SessionLocal
    app.dependency_overrides[get_db] = override_get_db
    _audit_mod.SessionLocal = TestingSessionLocal
    yield
    _audit_mod.SessionLocal = prev_audit_session
    if prev is not None:
        app.dependency_overrides[get_db] = prev
    else:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture(autouse=True)
def clean_reveal_state():
    """Ensure clean reveal state before and after each test."""
    revoke_reveal()
    yield
    revoke_reveal()


@pytest.fixture
def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def reviewer_user(db_session):
    user_id = str(uuid4())
    user = User(
        id=user_id,
        email="creation_reviewer@concord.health",
        hashed_password=get_password_hash("Pass123!"),
        is_active=True,
        is_admin=False,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    yield user
    db_session.query(User).filter(User.id == user_id).delete()
    db_session.commit()


@pytest.fixture
def admin_user(db_session):
    user_id = str(uuid4())
    user = User(
        id=user_id,
        email="creation_admin@concord.health",
        hashed_password=get_password_hash("AdminPass123!"),
        is_active=True,
        is_admin=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    yield user
    db_session.query(User).filter(User.id == user_id).delete()
    db_session.commit()


@pytest.fixture
def reviewer_token(reviewer_user):
    return create_access_token(data={"sub": str(reviewer_user.id), "tv": reviewer_user.token_version})


@pytest.fixture
def admin_token(admin_user):
    return create_access_token(data={"sub": str(admin_user.id), "tv": admin_user.token_version})


# ===========================================================================
# TESTS
# ===========================================================================

def test_reviewer_patient_creation_persists_unmasked_in_db_but_returns_masked_response(
    reviewer_token, reviewer_user, db_session
):
    """1. Patient creation succeeds and data is persisted unmasked in the database.
    2. The HTTP response adheres to the masking policy (is_masked: True, raw PII masked).
    """
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    payload = {
        "first_name": "Danielle",
        "last_name": "Davidson",
        "middle_name": "Dawn",
        "date_of_birth": "1988-08-18",
        "gender": "F",
        "phone": "555-432-1098",
        "email": "danielle.davidson@synthetic.org",
        "address": "400 Delta Court, Boston, MA",
        "postal_code": "02118",
        "marital_status": "Single",
    }

    resp = client.post("/api/v1/patients/", json=payload, headers=headers)
    assert resp.status_code == 200
    res_data = resp.json()

    # Verify Response Masking Policy:
    assert res_data["is_masked"] is True
    # Name is masked (first letter preserved, rest bullets)
    assert res_data["first_name"] != "Danielle"
    assert res_data["first_name"].startswith("D")
    assert "•" in res_data["first_name"]
    assert res_data["last_name"] != "Davidson"
    assert res_data["last_name"].startswith("D")
    # Date of birth month/day masked
    assert res_data["date_of_birth"] != "1988-08-18"
    assert res_data["date_of_birth"].startswith("1988-")
    # Email local part masked
    assert res_data["email"] != "danielle.davidson@synthetic.org"
    assert res_data["email"].startswith("d")
    assert "@synthetic.org" in res_data["email"]
    # Phone digits masked except last 4
    assert res_data["phone"].endswith("1098")
    assert "•" in res_data["phone"]

    # Verify Database Persistence (Original data stored unmasked):
    created_id = UUID(res_data["concord_patient_id"])
    persisted = db_session.get(ConcordPatient, created_id)
    assert persisted is not None
    assert persisted.first_name == "Danielle"
    assert persisted.last_name == "Davidson"
    assert persisted.middle_name == "Dawn"
    assert str(persisted.date_of_birth) == "1988-08-18"
    assert persisted.phone == "555-432-1098"
    assert persisted.email == "danielle.davidson@synthetic.org"
    assert persisted.address == "400 Delta Court, Boston, MA"
    assert persisted.postal_code == "02118"

    # Clean up created record
    db_session.delete(persisted)
    db_session.commit()


def test_patient_creation_does_not_create_reveal_grant(
    reviewer_token, reviewer_user, db_session
):
    """3. Creating a patient does NOT grant reveal privileges for that patient.
    Subsequent GET requests return masked data until explicit reveal is requested.
    """
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    payload = {
        "first_name": "Edward",
        "last_name": "Ellis",
        "date_of_birth": "1972-12-05",
        "gender": "M",
        "phone": "555-888-9999",
        "email": "edward.ellis@synthetic.org",
        "address": "500 Echo Way, Cambridge, MA",
        "postal_code": "02139",
    }

    create_resp = client.post("/api/v1/patients/", json=payload, headers=headers)
    assert create_resp.status_code == 200
    created_id_str = create_resp.json()["concord_patient_id"]

    # Verify no reveal grant exists for this user and patient:
    assert is_reveal_active(reviewer_user.id, created_id_str) is False
    status_resp = client.get(
        f"/api/v1/patients/reveal/status?patient_id={created_id_str}",
        headers=headers,
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["revealed"] is False

    # Fetching the newly created patient via GET returns masked data:
    get_resp = client.get(f"/api/v1/patients/{created_id_str}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["is_masked"] is True
    assert get_resp.json()["first_name"] != "Edward"

    # Clean up
    created_id = UUID(created_id_str)
    persisted = db_session.get(ConcordPatient, created_id)
    if persisted:
        db_session.delete(persisted)
        db_session.commit()


def test_admin_patient_creation_follows_same_masking_policy(
    admin_token, admin_user, db_session
):
    """4. Administrator creating a patient also receives a masked response
    under the principle of least privilege / safe default.
    """
    headers = {"Authorization": f"Bearer {admin_token}"}
    payload = {
        "first_name": "Fiona",
        "last_name": "Fisher",
        "date_of_birth": "1995-02-14",
        "gender": "F",
        "phone": "555-777-6666",
        "email": "fiona.fisher@synthetic.org",
        "address": "600 Foxtrot Lane, Boston, MA",
        "postal_code": "02120",
    }

    create_resp = client.post("/api/v1/patients/", json=payload, headers=headers)
    assert create_resp.status_code == 200
    admin_data = create_resp.json()

    assert admin_data["is_masked"] is True
    assert admin_data["first_name"] != "Fiona"
    assert admin_data["first_name"].startswith("F")
    assert admin_data["email"] != "fiona.fisher@synthetic.org"

    # Clean up
    created_id = UUID(admin_data["concord_patient_id"])
    persisted = db_session.get(ConcordPatient, created_id)
    if persisted:
        db_session.delete(persisted)
        db_session.commit()


def test_audit_event_logged_on_patient_creation(
    reviewer_token, reviewer_user, db_session
):
    """5. Patient creation is properly recorded in the audit trail without raw PII."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    payload = {
        "first_name": "George",
        "last_name": "Gray",
        "date_of_birth": "1960-05-30",
        "gender": "M",
        "phone": "555-222-3333",
        "email": "george.gray@synthetic.org",
        "address": "700 Golf Road, Boston, MA",
        "postal_code": "02121",
    }

    create_resp = client.post("/api/v1/patients/", json=payload, headers=headers)
    assert create_resp.status_code == 200
    created_id_str = create_resp.json()["concord_patient_id"]

    # Verify audit trail
    events = get_audit_events(category="Record change", limit=10)
    creation_event = next(
        (e for e in events if e["action"] == "Patient created" and created_id_str in e["resource"]),
        None,
    )
    assert creation_event is not None
    assert creation_event["user"] == reviewer_user.email
    assert creation_event["result"] == "Success"
    # Ensure raw names/PII are not exposed in the audit resource
    assert "George" not in creation_event["resource"]
    assert "Gray" not in creation_event["resource"]

    # Clean up
    created_id = UUID(created_id_str)
    persisted = db_session.get(ConcordPatient, created_id)
    if persisted:
        db_session.delete(persisted)
        db_session.commit()
