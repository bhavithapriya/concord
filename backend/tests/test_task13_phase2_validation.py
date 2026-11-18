"""Validation test suite for Concord Task 13 (Phase 2):
Testing and reproducing identified security edge-case findings:
- Finding T-03: Temporary reveal scoping (user vs. patient-specific, list unmasking, pagination check)
- Finding T-04: Audit access control (unauthenticated vs. reviewer vs. admin)
- Finding T-05: Patient creation response unmasking and audit logging
- Finding T-06: Masking engine edge cases with irregular, malformed, or unusual inputs

STRICT RULE: Validation only. No application source code is modified.
"""
import os
import sys
import time
from datetime import date, datetime, timezone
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

from app.core.audit import (
    get_audit_events,
    record_audit_event,
    verify_audit_integrity,
)
from app.core.base import Base
from app.core.database import get_db
from app.core.masking import (
    mask_address,
    mask_dob,
    mask_email,
    mask_name,
    mask_patient_dict,
    mask_phone,
    mask_postal_code,
)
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
def admin_user(db_session):
    user_id = str(uuid4())
    user = User(
        id=user_id,
        email="test_admin@concord.health",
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
def reviewer_user(db_session):
    user_id = str(uuid4())
    user = User(
        id=user_id,
        email="test_reviewer@concord.health",
        hashed_password=get_password_hash("ReviewerPass123!"),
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
def admin_token(admin_user):
    return create_access_token(data={"sub": admin_user.id})


@pytest.fixture
def reviewer_token(reviewer_user):
    return create_access_token(data={"sub": reviewer_user.id})


@pytest.fixture
def synthetic_patients(db_session):
    """Create two distinct synthetic patients: Patient A and Patient B."""
    patient_a_id = uuid4()
    patient_b_id = uuid4()

    patient_a = ConcordPatient(
        concord_patient_id=patient_a_id,
        first_name="Alice",
        last_name="Adams",
        middle_name="Ann",
        date_of_birth=date(1980, 1, 15),
        gender="F",
        phone="555-111-2222",
        email="alice.adams@synthetic.org",
        address="100 Alpha Way, Boston, MA",
        postal_code="02115",
        marital_status="Single",
    )
    patient_b = ConcordPatient(
        concord_patient_id=patient_b_id,
        first_name="Bob",
        last_name="Baker",
        middle_name="Brian",
        date_of_birth=date(1975, 6, 20),
        gender="M",
        phone="555-333-4444",
        email="bob.baker@synthetic.org",
        address="200 Beta Street, Cambridge, MA",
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
        ConcordPatient.concord_patient_id.in_([patient_a_id, patient_b_id])
    ).delete(synchronize_session=False)
    db_session.commit()


# ===========================================================================
# FINDING T-03 VALIDATION: REVEAL SCOPING & PAGINATION
# ===========================================================================

def test_t03_reveal_is_scoped_globally_to_user_not_patient(
    reviewer_token, synthetic_patients
):
    """VULNERABILITY REPRODUCTION:
    Test whether a reveal grant requested for Patient A unintentionally
    unmasks Patient B and the entire patient list.
    """
    patient_a, patient_b = synthetic_patients
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # 1. Before reveal, both patients are masked
    resp_a_masked = client.get(
        f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers
    )
    resp_b_masked = client.get(
        f"/api/v1/patients/{patient_b.concord_patient_id}", headers=headers
    )
    assert resp_a_masked.status_code == 200
    assert resp_b_masked.status_code == 200
    assert resp_a_masked.json()["is_masked"] is True
    assert resp_a_masked.json()["first_name"] != "Alice"
    assert resp_b_masked.json()["is_masked"] is True
    assert resp_b_masked.json()["first_name"] != "Bob"

    # 2. User requests temporary reveal specifically stating intention for Patient A in reason
    reveal_payload = {
        "reason": f"Consultation for Patient A ({patient_a.concord_patient_id})",
        "duration_minutes": 5,
    }
    reveal_resp = client.post(
        "/api/v1/patients/reveal", json=reveal_payload, headers=headers
    )
    assert reveal_resp.status_code == 200
    assert reveal_resp.json()["revealed"] is True

    # 3. Access Patient A -> Unmasked (Intended)
    resp_a_unmasked = client.get(
        f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers
    )
    assert resp_a_unmasked.status_code == 200
    assert resp_a_unmasked.json()["is_masked"] is False
    assert resp_a_unmasked.json()["first_name"] == "Alice"
    assert resp_a_unmasked.json()["email"] == "alice.adams@synthetic.org"

    # 4. Access Patient B -> VULNERABILITY CHECK:
    # Does Patient B become unmasked even though reveal was intended only for Patient A?
    resp_b_check = client.get(
        f"/api/v1/patients/{patient_b.concord_patient_id}", headers=headers
    )
    assert resp_b_check.status_code == 200
    # REPRODUCED: Patient B is unmasked because reveal is user-scoped, not patient-scoped!
    b_data = resp_b_check.json()
    is_patient_b_unmasked = (
        b_data["is_masked"] is False and b_data["first_name"] == "Bob"
    )

    # 5. List all patients -> VULNERABILITY CHECK:
    # Does the entire patient roster become unmasked in bulk?
    resp_list = client.get("/api/v1/patients/", headers=headers)
    assert resp_list.status_code == 200
    patients_list = resp_list.json()
    all_unmasked = all(p["is_masked"] is False for p in patients_list)

    # 6. Verify expiration and revocation behavior
    hide_resp = client.post("/api/v1/patients/reveal/hide", headers=headers)
    assert hide_resp.status_code == 200
    resp_a_remasked = client.get(
        f"/api/v1/patients/{patient_a.concord_patient_id}", headers=headers
    )
    assert resp_a_remasked.json()["is_masked"] is True

    # Assert and document the reproduced vulnerability condition
    assert is_patient_b_unmasked, "Vulnerability T-03: Patient B was unmasked by Patient A's reveal"
    assert all_unmasked, "Vulnerability T-03: Patient list was completely unmasked in bulk"


def test_t03_patient_list_pagination_absence(reviewer_token):
    """VULNERABILITY REPRODUCTION:
    Determine whether GET /api/v1/patients/ supports or lacks pagination parameters (limit/offset).
    """
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # Pass limit and offset query params
    resp = client.get("/api/v1/patients/?limit=1&offset=0", headers=headers)
    assert resp.status_code == 200

    # Inspect endpoint signature: patients.py does not define limit or offset parameters.
    # The endpoint calls db.query(ConcordPatient).all(), ignoring query parameters.
    from inspect import signature
    from app.api.v1.patients import get_patients

    sig = signature(get_patients)
    param_names = list(sig.parameters.keys())

    # Documentation of vulnerability: 'limit' and 'offset' are NOT in get_patients params
    has_pagination = "limit" in param_names and "offset" in param_names
    assert not has_pagination, "Vulnerability T-03: GET /patients lacks pagination controls"


# ===========================================================================
# FINDING T-04 VALIDATION: AUDIT ACCESS CONTROL
# ===========================================================================

def test_t04_audit_access_control(admin_token, reviewer_token):
    """VULNERABILITY REPRODUCTION:
    Test audit endpoints with:
    1. Unauthenticated client -> Expected 401 Unauthorized
    2. Ordinary reviewer -> VULNERABILITY CHECK: Does it allow 200 OK?
    3. Administrator -> Expected 200 OK
    """
    # 1. Unauthenticated access
    unauth_list = client.get("/api/v1/audit/")
    unauth_verify = client.get("/api/v1/audit/verify")
    assert unauth_list.status_code == 401
    assert unauth_verify.status_code == 401

    # 2. Administrator access
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    admin_list = client.get("/api/v1/audit/", headers=admin_headers)
    admin_verify = client.get("/api/v1/audit/verify", headers=admin_headers)
    assert admin_list.status_code == 200
    assert admin_verify.status_code == 200
    assert isinstance(admin_list.json(), list)
    assert admin_verify.json()["verified"] is True

    # 3. Ordinary reviewer access (Non-admin) -> VULNERABILITY CHECK
    reviewer_headers = {"Authorization": f"Bearer {reviewer_token}"}
    reviewer_list = client.get("/api/v1/audit/", headers=reviewer_headers)
    reviewer_verify = client.get("/api/v1/audit/verify", headers=reviewer_headers)

    # REPRODUCED: Reviewer is granted HTTP 200 access to full audit trail and verify endpoint
    # because router uses get_current_active_user instead of get_current_admin_user!
    assert reviewer_list.status_code == 200, "Vulnerability T-04: Ordinary reviewer can view audit logs"
    assert reviewer_verify.status_code == 200, "Vulnerability T-04: Ordinary reviewer can trigger audit verify"
    assert len(reviewer_list.json()) >= 0


# ===========================================================================
# FINDING T-05 VALIDATION: PATIENT CREATION RESPONSE UNMASKING
# ===========================================================================

def test_t05_patient_creation_response_unmasked_when_reveal_inactive(
    reviewer_token, admin_token
):
    """VULNERABILITY REPRODUCTION:
    Test whether creating a patient when reveal is INACTIVE returns
    unmasked PII in the HTTP response.
    """
    reviewer_headers = {"Authorization": f"Bearer {reviewer_token}"}

    # Ensure reveal is inactive for the reviewer
    assert is_reveal_active("any") is False

    synthetic_payload = {
        "first_name": "Catherine",
        "last_name": "Clark",
        "middle_name": "Claire",
        "date_of_birth": "1990-11-25",
        "gender": "F",
        "phone": "555-987-6543",
        "email": "catherine.clark@synthetic.org",
        "address": "300 Gamma Blvd, Boston, MA",
        "postal_code": "02116",
        "marital_status": "Single",
    }

    # Reviewer creates patient without active reveal grant
    create_resp = client.post(
        "/api/v1/patients/",
        json=synthetic_payload,
        headers=reviewer_headers,
    )
    assert create_resp.status_code == 200
    created_data = create_resp.json()

    # VULNERABILITY CHECK:
    # Does the response return the raw unmasked name and email despite reveal being inactive?
    # Notice patients.py line 149: return _format_patient_response(db_patient, is_unmasked=True)
    is_name_unmasked = created_data["first_name"] == "Catherine"
    is_email_unmasked = created_data["email"] == "catherine.clark@synthetic.org"
    is_masked_flag = created_data.get("is_masked")

    # Verify audit event was recorded
    audit_events = get_audit_events(category="Record change", limit=10)
    creation_event = next(
        (e for e in audit_events if e["action"] == "Patient created" and str(created_data["concord_patient_id"]) in e["resource"]),
        None,
    )
    assert creation_event is not None
    assert creation_event["user"] == "test_reviewer@concord.health"
    assert creation_event["result"] == "Success"

    # REPRODUCED: Unmasked PII is returned on patient creation
    assert is_name_unmasked, "Vulnerability T-05: Patient creation returns unmasked first_name"
    assert is_email_unmasked, "Vulnerability T-05: Patient creation returns unmasked email"
    assert is_masked_flag is False, "Vulnerability T-05: is_masked is False despite inactive reveal"


# ===========================================================================
# FINDING T-06 VALIDATION: MASKING ENGINE EDGE CASES
# ===========================================================================

def test_t06_mask_email_edge_cases():
    """VULNERABILITY REPRODUCTION:
    Test email masking with malformed or irregular inputs.
    """
    # 1. Normal valid email
    masked_normal = mask_email("john.doe@hospital.org")
    assert masked_normal.startswith("j")
    assert masked_normal.endswith("@hospital.org")
    assert "•" in masked_normal

    # 2. Malformed email without '@'
    # VULNERABILITY CHECK: If an invalid email is provided (or raw text), does it leak unchanged?
    malformed_no_at = "john.doe.hospital.org"
    result_no_at = mask_email(malformed_no_at)
    # masking.py line 82: if not v or "@" not in v: return v
    leaked_no_at = (result_no_at == malformed_no_at)

    # 3. Empty string and None
    assert mask_email("") == ""
    assert mask_email(None) is None

    # 4. Short local part (1 char)
    result_short = mask_email("a@hospital.org")
    assert result_short == "•@hospital.org"

    # 5. Local part with special characters / Unicode
    result_unicode = mask_email("josé@hospital.org")
    assert result_unicode.startswith("j")
    assert "@hospital.org" in result_unicode

    assert leaked_no_at, "Vulnerability T-06: Email without '@' is returned completely unmasked"


def test_t06_mask_phone_edge_cases():
    """VULNERABILITY REPRODUCTION:
    Test phone masking with short or irregular numbers.
    """
    # 1. Standard 10-digit phone
    assert mask_phone("555-867-5309").endswith("5309")
    assert "•" in mask_phone("555-867-5309")

    # 2. Short phone number (<= 4 digits)
    # VULNERABILITY CHECK: masking.py line 60: if len(digits) <= 4: return "•••" + "".join(digits)
    # All digits of the short phone number remain exposed
    short_phone = "1234"
    result_short = mask_phone(short_phone)
    assert result_short == "•••1234"  # Exposed all 4 digits

    short_3 = "911"
    assert mask_phone(short_3) == "•••911"

    # 3. None, empty, "not recorded"
    assert mask_phone(None) is None
    assert mask_phone("") == ""
    assert mask_phone("not recorded") == "not recorded"

    # 4. Phone with international prefix and extensions
    intl = "+1 (800) 555-0199"
    result_intl = mask_phone(intl)
    assert result_intl.endswith("0199")


def test_t06_mask_dob_edge_cases():
    """Test DOB masking with expected and unexpected formats."""
    # 1. ISO format: YYYY-MM-DD
    assert mask_dob("1985-04-12") == "1985-••-••"
    assert mask_dob(date(1985, 4, 12)) == "1985-••-••"

    # 2. Slash format: YYYY/MM/DD
    assert mask_dob("1985/04/12") == "1985-••-••"

    # 3. US format: MM/DD/YYYY
    assert mask_dob("04/12/1985") == "••-••-1985"

    # 4. European format: DD-MM-YYYY
    assert mask_dob("12-04-1985") == "••-••-1985"

    # 5. Unexpected non-date format
    # masking.py line 52: returns "••••-••-••" (fails safe!)
    assert mask_dob("unknown-date") == "••••-••-••"
    assert mask_dob("123") == "••••-••-••"
    assert mask_dob(None) is None


def test_t06_mask_name_edge_cases():
    """Test name masking with short, whitespace, single-letter, and Unicode names."""
    # 1. Standard name
    assert mask_name("John Doe") == "J••• D••"

    # 2. Single letter names
    # masking.py line 32: if len(w) <= 1: masked_words.append(w)
    assert mask_name("J D") == "J D"

    # 3. Unicode and accented names
    assert mask_name("José Peña") == "J••• P•••"
    assert mask_name("O'Connor") == "O•••••••"
    assert mask_name("Anne-Marie") == "A•••••••••"

    # 4. None and empty
    assert mask_name(None) is None
    assert mask_name("") == ""
    assert mask_name("   ") == ""


def test_t06_mask_address_and_postal_code_edge_cases():
    """Test address and postal code masking edge cases."""
    # 1. Comma-separated address
    addr1 = "123 Main St, Suite 400, Boston, MA"
    masked1 = mask_address(addr1)
    # First part masked, rest preserved
    assert "Boston, MA" in masked1
    assert "Main" not in masked1

    # 2. No-comma address (e.g. "PO Box 123")
    addr2 = "PO Box 123"
    masked2 = mask_address(addr2)
    assert "123" in masked2

    # 3. Postal code with <= 3 characters
    assert mask_postal_code("02") == "••"
    assert mask_postal_code("021") == "•••"
    assert mask_postal_code("02115") == "021••"
    assert mask_postal_code(None) is None
    assert mask_postal_code("") == ""
