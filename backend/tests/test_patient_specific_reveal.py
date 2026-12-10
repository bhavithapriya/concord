"""Isolated test suite for Task 13 Phase 3A: Fix T-03 (Patient-Specific Temporary Reveal & Pagination).

Verifies:
1. Reveal Patient A with patient UUID and clinical justification.
2. Patient A is unmasked when accessed by the authorized user.
3. Patient B remains masked when accessed by the authorized user.
4. Patient list (GET /patients/) remains masked (prevents mass unmasking).
5. Reveal expiration after duration_seconds.
6. Patient-specific revocation (revoking Patient A only revokes Patient A).
7. Different user cannot use another user's grant (User 2 accesses Patient A and gets masked data).
8. Reveal status returns active for revealed patient and inactive for unrevealed patient.
9. Pagination default behavior (limit 50, offset 0).
10. Pagination limits (custom limit and offset).
11. Empty result handling (offset beyond count returns []).
"""
import os
import sys
import time
from datetime import date
from uuid import uuid4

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
    """Ensure get_db override is active only during this test module."""
    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    yield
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
def user_reviewer_1(db_session):
    user_id = str(uuid4())
    user = User(
        id=user_id,
        email="reviewer1@concord.health",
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
def user_reviewer_2(db_session):
    user_id = str(uuid4())
    user = User(
        id=user_id,
        email="reviewer2@concord.health",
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
def token_user_1(user_reviewer_1):
    return create_access_token(data={"sub": str(user_reviewer_1.id), "tv": user_reviewer_1.token_version})


@pytest.fixture
def token_user_2(user_reviewer_2):
    return create_access_token(data={"sub": str(user_reviewer_2.id), "tv": user_reviewer_2.token_version})


@pytest.fixture
def patients_ab(db_session):
    """Seed synthetic patients A and B."""
    id_a = uuid4()
    id_b = uuid4()

    patient_a = ConcordPatient(
        concord_patient_id=id_a,
        first_name="Alexander",
        last_name="Archer",
        middle_name="Arthur",
        date_of_birth=date(1984, 3, 10),
        gender="M",
        phone="555-101-2002",
        email="alex.archer@synthetic.org",
        address="101 Archer Ave, Boston, MA",
        postal_code="02115",
        marital_status="Single",
    )
    patient_b = ConcordPatient(
        concord_patient_id=id_b,
        first_name="Beatrice",
        last_name="Bishop",
        middle_name="Belle",
        date_of_birth=date(1991, 7, 22),
        gender="F",
        phone="555-303-4004",
        email="beatrice.bishop@synthetic.org",
        address="202 Bishop Blvd, Cambridge, MA",
        postal_code="02138",
        marital_status="Married",
    )

    db_session.add(patient_a)
    db_session.add(patient_b)
    db_session.commit()
    db_session.refresh(patient_a)
    db_session.refresh(patient_b)

    yield patient_a, patient_b

    db_session.query(ConcordPatient).filter(
        ConcordPatient.concord_patient_id.in_([id_a, id_b])
    ).delete(synchronize_session=False)
    db_session.commit()


# ===========================================================================
# TESTS
# ===========================================================================

def test_reveal_patient_a_unmasks_only_patient_a(token_user_1, patients_ab):
    """1. Reveal Patient A unmasks Patient A.
    2. Patient B remains masked for the same user.
    """
    patient_a, patient_b = patients_ab
    headers = {"Authorization": f"Bearer {token_user_1}"}

    # Request reveal specifically for Patient A
    resp = client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": str(patient_a.concord_patient_id),
            "reason": "Consultation for Cardiology assessment",
            "duration_minutes": 5,
        },
        headers=headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["revealed"] is True
    assert data["patient_id"] == str(patient_a.concord_patient_id)

    # Access Patient A -> Unmasked
    resp_a = client.get(
        f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers
    )
    assert resp_a.status_code == 200
    a_data = resp_a.json()
    assert a_data["first_name"] == "Alexander"
    assert a_data["last_name"] == "Archer"
    assert a_data["is_masked"] is False

    # Access Patient B -> Remains Masked!
    resp_b = client.get(
        f"/api/v1/patients/{patient_b.concord_patient_id}", headers=headers
    )
    assert resp_b.status_code == 200
    b_data = resp_b.json()
    assert b_data["first_name"] != "Beatrice"
    assert b_data["last_name"] != "Bishop"
    assert b_data["first_name"].startswith("B")
    assert b_data["is_masked"] is True


def test_patient_list_remains_masked(token_user_1, patients_ab):
    """3. Patient list (GET /patients/) remains masked even when Patient A is revealed."""
    patient_a, patient_b = patients_ab
    headers = {"Authorization": f"Bearer {token_user_1}"}

    # Reveal Patient A
    client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": str(patient_a.concord_patient_id),
            "reason": "Clinical review",
            "duration_minutes": 5,
        },
        headers=headers,
    )

    # Query patient list
    resp = client.get("/api/v1/patients/", headers=headers)
    assert resp.status_code == 200
    patients = resp.json()
    assert len(patients) >= 2

    # All records in the list view MUST remain masked
    assert all(p["is_masked"] is True for p in patients)


def test_reveal_expiration(token_user_1, patients_ab):
    """4. Reveal grant expires after duration."""
    patient_a, _ = patients_ab

    # Direct engine check with short duration
    grant_reveal(
        user_id="user_exp",
        user_email="exp@concord.health",
        patient_id=str(patient_a.concord_patient_id),
        reason="Rapid consultation",
        duration_seconds=1,
    )
    assert is_reveal_active("user_exp", str(patient_a.concord_patient_id)) is True
    time.sleep(1.2)
    assert is_reveal_active("user_exp", str(patient_a.concord_patient_id)) is False


def test_patient_specific_revocation(token_user_1, patients_ab):
    """5. Patient-specific revocation: Revoking Patient A only revokes Patient A."""
    patient_a, patient_b = patients_ab
    headers = {"Authorization": f"Bearer {token_user_1}"}

    # Reveal both Patient A and Patient B
    client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": str(patient_a.concord_patient_id),
            "reason": "Reviewing Patient A",
            "duration_minutes": 5,
        },
        headers=headers,
    )
    client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": str(patient_b.concord_patient_id),
            "reason": "Reviewing Patient B",
            "duration_minutes": 5,
        },
        headers=headers,
    )

    # Verify both are unmasked
    assert client.get(f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers).json()["is_masked"] is False
    assert client.get(f"/api/v1/patients/{patient_b.concord_patient_id}", headers=headers).json()["is_masked"] is False

    # Revoke ONLY Patient A
    hide_resp = client.post(
        f"/api/v1/patients/reveal/hide?patient_id={patient_a.concord_patient_id}",
        headers=headers,
    )
    assert hide_resp.status_code == 200
    assert hide_resp.json()["patient_id"] == str(patient_a.concord_patient_id)

    # Patient A is now masked
    assert client.get(f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers).json()["is_masked"] is True

    # Patient B REMAINS UNMASKED!
    assert client.get(f"/api/v1/patients/{patient_b.concord_patient_id}", headers=headers).json()["is_masked"] is False


def test_different_user_cannot_access_other_users_grant(
    token_user_1, token_user_2, patients_ab
):
    """6. User 2 cannot use User 1's reveal grant."""
    patient_a, _ = patients_ab
    headers_1 = {"Authorization": f"Bearer {token_user_1}"}
    headers_2 = {"Authorization": f"Bearer {token_user_2}"}

    # User 1 requests reveal for Patient A
    client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": str(patient_a.concord_patient_id),
            "reason": "Doctor 1 consultation",
            "duration_minutes": 5,
        },
        headers=headers_1,
    )

    # User 1 gets unmasked data
    resp_1 = client.get(f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers_1)
    assert resp_1.json()["is_masked"] is False

    # User 2 accesses Patient A -> MUST BE MASKED
    resp_2 = client.get(f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers_2)
    assert resp_2.status_code == 200
    assert resp_2.json()["is_masked"] is True
    assert resp_2.json()["first_name"] != "Alexander"


def test_reveal_status_for_appropriate_patient(token_user_1, patients_ab):
    """7. Reveal status returns active for revealed patient and inactive for unrevealed patient."""
    patient_a, patient_b = patients_ab
    headers = {"Authorization": f"Bearer {token_user_1}"}

    # Reveal Patient A
    client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": str(patient_a.concord_patient_id),
            "reason": "Status check test",
            "duration_minutes": 5,
        },
        headers=headers,
    )

    # Status for Patient A -> Active
    status_a = client.get(
        f"/api/v1/patients/reveal/status?patient_id={patient_a.concord_patient_id}",
        headers=headers,
    )
    assert status_a.status_code == 200
    assert status_a.json()["revealed"] is True
    assert status_a.json()["remaining_seconds"] > 0
    assert status_a.json()["patient_id"] == str(patient_a.concord_patient_id)

    # Status for Patient B -> Inactive
    status_b = client.get(
        f"/api/v1/patients/reveal/status?patient_id={patient_b.concord_patient_id}",
        headers=headers,
    )
    assert status_b.status_code == 200
    assert status_b.json()["revealed"] is False
    assert status_b.json()["remaining_seconds"] == 0


def test_pagination_default_behavior(token_user_1, db_session):
    """8. Pagination default behavior: returns up to 50 records by default."""
    headers = {"Authorization": f"Bearer {token_user_1}"}
    resp = client.get("/api/v1/patients/", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) <= 50


def test_pagination_limits_and_offsets(token_user_1, patients_ab):
    """9. Pagination limit and offset parameters work correctly."""
    headers = {"Authorization": f"Bearer {token_user_1}"}

    # Request limit 1, offset 0
    resp_page_1 = client.get("/api/v1/patients/?limit=1&offset=0", headers=headers)
    assert resp_page_1.status_code == 200
    page_1 = resp_page_1.json()
    assert len(page_1) == 1

    # Request limit 1, offset 1
    resp_page_2 = client.get("/api/v1/patients/?limit=1&offset=1", headers=headers)
    assert resp_page_2.status_code == 200
    page_2 = resp_page_2.json()
    assert len(page_2) == 1

    # The two pages must have different patient IDs
    assert page_1[0]["concord_patient_id"] != page_2[0]["concord_patient_id"]

    # Invalid limits are rejected by Pydantic Query validation
    assert client.get("/api/v1/patients/?limit=0", headers=headers).status_code == 422
    assert client.get("/api/v1/patients/?limit=101", headers=headers).status_code == 422
    assert client.get("/api/v1/patients/?offset=-1", headers=headers).status_code == 422


def test_pagination_empty_result_handling(token_user_1):
    """10. Offset beyond total count returns empty list []."""
    headers = {"Authorization": f"Bearer {token_user_1}"}
    resp = client.get("/api/v1/patients/?limit=50&offset=99999", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []
