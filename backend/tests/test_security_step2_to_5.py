"""Automated test suite for Concord Task 12 (Steps 2 to 5):
- Step 2: Authorization, Role-Based Access Control & Reviewer Identity Binding
- Step 3: Patient Data Protection, PII Masking & Temporary Reveal Lifecycle
- Step 4: Tamper-Evident Audit Logging & Cryptographic Hash-Chain Verification
- Step 5: Verification & Hardening
"""
import os
import sys
import time
from datetime import date, datetime, timezone
from uuid import   UUID,uuid4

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

# Ensure the backend directory is in PYTHONPATH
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
from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
)
from app.models.feedback_record import FeedbackRecord
from app.models.match_result import MatchResult
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.review_record import ReviewRecord
from app.models.user import User

# In-memory SQLite for testing
TEST_DB_URL = "sqlite+pysqlite:///:memory:"
test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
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
def clean_state():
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
        email="admin@concord.health",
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
        email="reviewer@concord.health",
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
    return create_access_token(data={"sub": str(admin_user.id), "tv": admin_user.token_version})


@pytest.fixture
def reviewer_token(reviewer_user):
    return create_access_token(data={"sub": str(reviewer_user.id), "tv": reviewer_user.token_version})


@pytest.fixture
def sample_patient(db_session):
    patient_id = uuid4()
    patient = ConcordPatient(
        concord_patient_id=patient_id,
        first_name="Eleanor",
        last_name="Vance",
        middle_name="Rose",
        date_of_birth=date(1982, 4, 15),
        gender="F",
        phone="555-867-5309",
        email="eleanor.vance@example.org",
        address="742 Evergreen Terrace",
        postal_code="97477",
        marital_status="Married",
    )
    db_session.add(patient)
    db_session.commit()
    db_session.refresh(patient)
    yield patient
    db_session.query(ConcordPatient).filter(
        ConcordPatient.concord_patient_id == patient_id
    ).delete()
    db_session.commit()


# ---------------------------------------------------------------------------
# STEP 3: PII MASKING UNIT TESTS
# (masking.py uses • bullet character, not *)
# ---------------------------------------------------------------------------


def test_mask_name():
    result = mask_name("John")
    assert result is not None
    assert result.startswith("J")
    assert len(result) == 4  # J + 3 mask chars
    assert mask_name(None) is None
    assert mask_name("") == ""


def test_mask_dob():
    # Format: YYYY-••-•• (year preserved, month/day masked)
    result = mask_dob("1985-06-20")
    assert result is not None
    assert result.startswith("1985-")
    result2 = mask_dob(date(1985, 6, 20))
    assert result2 is not None
    assert result2.startswith("1985-")
    assert mask_dob(None) is None


def test_mask_phone():
    masked = mask_phone("555-867-5309")
    assert masked is not None
    assert masked.endswith("5309")
    # Digits before last 4 should be masked
    assert len(masked) > 4


def test_mask_email():
    masked = mask_email("eleanor.vance@example.org")
    assert masked is not None
    assert masked.startswith("e")
    assert "@example.org" in masked
    assert len(masked.split("@")[0]) > 1  # local part has mask chars


def test_mask_address():
    masked = mask_address("742 Evergreen Terrace")
    assert masked is not None
    # Last word (Terrace) should be preserved
    assert "Terrace" in masked


def test_mask_postal_code():
    result = mask_postal_code("97477")
    assert result is not None
    assert result.startswith("97")
    assert len(result) == 5
    assert mask_postal_code(None) is None


def test_mask_patient_dict():
    raw = {
        "concord_patient_id": "CP-101",
        "first_name": "Eleanor",
        "last_name": "Vance",
        "date_of_birth": "1982-04-15",
        "phone": "555-867-5309",
        "email": "eleanor@example.org",
        "address": "742 Evergreen Terrace",
        "postal_code": "97477",
        "gender": "F",
    }
    masked = mask_patient_dict(raw)
    assert masked["first_name"] != "Eleanor"
    assert masked["first_name"].startswith("E")
    assert masked["last_name"] != "Vance"
    assert masked["last_name"].startswith("V")
    assert masked["date_of_birth"] != "1982-04-15"
    assert masked["date_of_birth"].startswith("1982-")
    assert masked["gender"] == "F"  # gender is not masked
    assert masked["is_masked"] is True


# ---------------------------------------------------------------------------
# STEP 3: PATIENT REVEAL LIFECYCLE TESTS
# ---------------------------------------------------------------------------


def test_patients_masked_by_default(reviewer_token, sample_patient):
    """GET /patients/ returns masked data when no reveal grant is active."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    response = client.get("/api/v1/patients/", headers=headers)
    assert response.status_code == 200
    patients = response.json()
    assert len(patients) >= 1
    # concord_patient_id comes back as a string UUID from the API
    target_id = str(sample_patient.concord_patient_id)
    target = next(
        (p for p in patients if str(p["concord_patient_id"]) == target_id),
        None,
    )
    assert target is not None, f"Patient {target_id} not found in response"
    # Names are masked: first letter preserved, rest replaced by • chars
    assert target["first_name"].startswith("E")
    assert target["first_name"] != "Eleanor"
    assert target["last_name"].startswith("V")
    assert target["last_name"] != "Vance"
    # DOB: year preserved, month/day masked
    assert target["date_of_birth"].startswith("1982-")
    assert target["date_of_birth"] != "1982-04-15"
    assert target["is_masked"] is True


def test_reveal_request_validation(reviewer_token):
    """Reveal request must reject empty/whitespace-only justification."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    # Whitespace-only reason must be rejected
    resp = client.post(
        "/api/v1/patients/reveal",
        json={"patient_id": str(uuid4()), "reason": "   "},
        headers=headers,
    )
    assert resp.status_code == 400
    # Error message should mention reason requirement
    detail = resp.json()["detail"].lower()
    assert any(word in detail for word in ("reason", "justification", "clinical", "required"))


def test_reveal_grant_and_unmasked_access(reviewer_token, sample_patient):
    """Valid reveal grant unmasks patient data; hide revokes it."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    patient_id_str = str(sample_patient.concord_patient_id)

    # 1. Grant reveal for Eleanor Vance
    reveal_resp = client.post(
        "/api/v1/patients/reveal",
        json={
            "patient_id": patient_id_str,
            "reason": "Resolving clinical mismatch for Cardiology consultation",
            "duration_minutes": 1,
        },
        headers=headers,
    )
    assert reveal_resp.status_code == 200
    reveal_data = reveal_resp.json()
    assert reveal_data["revealed"] is True
    assert reveal_data["reason"] == "Resolving clinical mismatch for Cardiology consultation"
    assert reveal_data["duration_minutes"] >= 1

    # 2. Status shows active for this patient
    status_resp = client.get(
        f"/api/v1/patients/reveal/status?patient_id={patient_id_str}",
        headers=headers,
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["revealed"] is True
    assert status_resp.json()["remaining_seconds"] > 0

    # 3. Patient data is unmasked
    pat_resp = client.get(
        f"/api/v1/patients/{sample_patient.concord_patient_id}", headers=headers
    )
    assert pat_resp.status_code == 200
    data = pat_resp.json()
    assert data["first_name"] == "Eleanor"
    assert data["last_name"] == "Vance"
    assert data["is_masked"] is False

    # 4. Hide revokes reveal for this patient
    hide_resp = client.post(
        f"/api/v1/patients/reveal/hide?patient_id={patient_id_str}",
        headers=headers,
    )
    assert hide_resp.status_code == 200
    hide_data = hide_resp.json()
    assert hide_data.get("revealed") is False or hide_data.get("status") == "hidden"

    # 5. Patient data is masked again
    pat_resp_after = client.get(
        f"/api/v1/patients/{sample_patient.concord_patient_id}", headers=headers
    )
    assert pat_resp_after.status_code == 200
    data_after = pat_resp_after.json()
    assert data_after["first_name"] != "Eleanor"
    assert data_after["is_masked"] is True


def test_reveal_expiration():
    """Temporary reveal expires after duration_seconds."""
    grant_reveal(
        user_id="test_exp_user",
        user_email="test_doc@concord.health",
        patient_id="test_exp_patient",
        reason="Rapid consultation",
        duration_seconds=1,
    )
    assert is_reveal_active("test_exp_user", "test_exp_patient") is True
    time.sleep(1.2)
    assert is_reveal_active("test_exp_user", "test_exp_patient") is False


# ---------------------------------------------------------------------------
# STEP 2: RBAC & REVIEWER IDENTITY TESTS
# ---------------------------------------------------------------------------


def test_admin_only_settings_thresholds(admin_token, reviewer_token):
    """Active reviewers can read thresholds, but only admins can update them."""
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    reviewer_headers = {"Authorization": f"Bearer {reviewer_token}"}

    reviewer_read = client.get(
        "/api/v1/settings/thresholds",
        headers=reviewer_headers,
    )
    assert reviewer_read.status_code == 200

    # Reviewer attempting PUT /settings/thresholds -> 403 Forbidden
    payload = {
        "match": 0.90,
        "reject": 0.45,
        "term": 0.92,
        "note": "Reviewer attempt to change policy",
    }
    rev_resp = client.put(
        "/api/v1/settings/thresholds", json=payload, headers=reviewer_headers
    )
    assert rev_resp.status_code == 403
    assert "administrator" in rev_resp.json()["detail"].lower()

    # Admin attempting PUT /settings/thresholds -> 200 OK
    admin_payload = {
        "match": 0.88,
        "reject": 0.48,
        "term": 0.91,
        "note": "Quarterly threshold tuning by Chief Medical Officer",
    }
    adm_resp = client.put(
        "/api/v1/settings/thresholds",
        json=admin_payload,
        headers=admin_headers,
    )
    assert adm_resp.status_code == 200
    assert adm_resp.json()["match"] == 0.88


def test_admin_only_patient_delete(
    admin_token, reviewer_token, sample_patient
):
    """Reviewers cannot delete patients; Admins can."""
    reviewer_headers = {"Authorization": f"Bearer {reviewer_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Reviewer attempt -> 403 Forbidden
    rev_resp = client.delete(
        f"/api/v1/patients/{sample_patient.concord_patient_id}",
        headers=reviewer_headers,
    )
    assert rev_resp.status_code == 403

    # Admin attempt -> 200 OK
    adm_resp = client.delete(
        f"/api/v1/patients/{sample_patient.concord_patient_id}",
        headers=admin_headers,
    )
    assert adm_resp.status_code == 200
    # delete_patient returns {"message": "Patient deleted successfully"}
    assert "delet" in str(adm_resp.json()).lower()


def test_reviewer_identity_binding_prevents_spoofing(
    db_session, reviewer_token, reviewer_user
):
    """Review submission automatically associates authenticated reviewer email, ignoring client-supplied reviewer string."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # Create a match result in REVIEW state
    match_id = uuid4()
    source_a_id = uuid4()
    source_b_id = uuid4()
    patient_a = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )
    patient_b = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )
    db_session.add_all([patient_a, patient_b])
    db_session.flush()
    db_session.add_all(
        [
            PatientSource(
                source_record_id=source_a_id,
                concord_patient_id=patient_a.concord_patient_id,
                source_system="Hospital_A",
                source_patient_id=f"A-{source_a_id}",
            ),
            PatientSource(
                source_record_id=source_b_id,
                concord_patient_id=patient_b.concord_patient_id,
                source_system="Hospital_B",
                source_patient_id=f"B-{source_b_id}",
            ),
        ]
    )
    match_result = MatchResult(
        match_result_id=match_id,
        source_a_record_id=source_a_id,
        source_b_record_id=source_b_id,
        decision="REVIEW",
        confidence=0.72,
        matched_fields=["gender"],
        conflicting_fields=["first_name"],
    )
    db_session.add(match_result)
    db_session.commit()

    # Client attempts to submit decision claiming to be 'chief_surgeon@hospital.org'
    decision_payload = {
        "human_decision": "MATCH",
        "correction": "Confirmed same patient despite nickname",
        "reviewer": "chief_surgeon@hospital.org",
    }
    resp = client.post(
        f"/api/v1/reviews/{str(match_id)}/decision",
        json=decision_payload,
        headers=headers,
    )
    assert resp.status_code == 200
    review_data = resp.json()

    # The returned and persisted reviewer MUST be the authenticated reviewer's email
    assert review_data["reviewer"] == reviewer_user.email
    assert review_data["reviewer"] != "chief_surgeon@hospital.org"

    # Verify directly in database
    db_review = (
        db_session.query(ReviewRecord)
        .filter(ReviewRecord.match_result_id == match_id)
        .first()
    )
    assert db_review is not None
    assert db_review.reviewer == reviewer_user.email

def test_ai_review_result_appears_in_pending_queue(
    db_session, reviewer_token, monkeypatch
):
    """AI-generated REVIEW results must appear in the pending review queue."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # 1. Create two independent Concord patients
    patient_a = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    patient_b = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    db_session.add_all([patient_a, patient_b])
    db_session.flush()

    # 2. Create source records from two different hospitals
    source_a_id = uuid4()
    source_b_id = uuid4()

    source_a = PatientSource(
        source_record_id=source_a_id,
        concord_patient_id=patient_a.concord_patient_id,
        source_system="Hospital_A",
        source_patient_id=f"A-{source_a_id}",
    )

    source_b = PatientSource(
        source_record_id=source_b_id,
        concord_patient_id=patient_b.concord_patient_id,
        source_system="Hospital_B",
        source_patient_id=f"B-{source_b_id}",
    )

    db_session.add_all([source_a, source_b])
    db_session.commit()

    # 3. Mock AI matching to return a REVIEW decision
    def mock_run_patient_matching(patient_a, patient_b):
        return {
            "match_result": "REVIEW",
            "confidence": 0.72,
            "comparison": {
                "first_name": {"match": True},
                "date_of_birth": {"match": False},
                "phone": {"match": None},
            },
            "llm_reason": "Conflicting identifiers require human review.",
            "evidence": [
                "First names match.",
                "Date of birth differs.",
            ],
        }

    monkeypatch.setattr(
        "app.api.v1.matching.run_patient_matching",
        mock_run_patient_matching,
    )

    # 4. Execute the actual FastAPI matching endpoint
    matching_response = client.post(
        "/api/v1/matching/run",
        json={
            "patient_a_id": str(source_a_id),
            "patient_b_id": str(source_b_id),
        },
        headers=headers,
    )

    assert matching_response.status_code == 200

    matching_data = matching_response.json()

    assert matching_data["decision"] == "REVIEW"
    assert matching_data["confidence"] == 0.72
    assert matching_data["matched_fields"] == ["first_name"]
    assert matching_data["conflicting_fields"] == ["date_of_birth"]

    match_result_id = matching_data["match_result_id"]

    # 5. Retrieve the actual pending review queue
    pending_response = client.get(
        "/api/v1/reviews/pending",
        headers=headers,
    )

    assert pending_response.status_code == 200

    pending_data = pending_response.json()

    # 6. Verify that the AI-generated result appears in the queue
    pending_item = next(
        (
            item
            for item in pending_data["items"]
            if item["match_result_id"] == match_result_id
        ),
        None,
    )

    assert pending_item is not None
    assert pending_item["ai_decision"] == "REVIEW"
    assert pending_item["confidence"] == 0.72
    assert pending_item["concord_patient_id_a"] == str(
        patient_a.concord_patient_id
    )
    assert pending_item["concord_patient_id_b"] == str(
        patient_b.concord_patient_id
    )
    assert "Conflicting identifiers require human review." in (
        pending_item["reason"]
    )


def test_human_feedback_submission_and_retrieval(
    db_session, reviewer_token
):
    """Verify feedback can be submitted and retrieved for a completed review."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # 1. Create two independent patients
    patient_a = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    patient_b = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    db_session.add_all([patient_a, patient_b])
    db_session.flush()

    # 2. Create source records
    source_a_id = uuid4()
    source_b_id = uuid4()

    db_session.add_all([
        PatientSource(
            source_record_id=source_a_id,
            concord_patient_id=patient_a.concord_patient_id,
            source_system="Hospital_A",
            source_patient_id=f"A-{source_a_id}",
        ),
        PatientSource(
            source_record_id=source_b_id,
            concord_patient_id=patient_b.concord_patient_id,
            source_system="Hospital_B",
            source_patient_id=f"B-{source_b_id}",
        ),
    ])

    # 3. Create an AI REVIEW result
    match_id = uuid4()

    db_session.add(
        MatchResult(
            match_result_id=match_id,
            source_a_record_id=source_a_id,
            source_b_record_id=source_b_id,
            decision="REVIEW",
            confidence=0.72,
            matched_fields=["first_name"],
            conflicting_fields=["date_of_birth"],
            reason="Conflicting identifiers require human review.",
        )
    )

    db_session.commit()

    # 4. Submit human decision (NO_MATCH)
    decision_response = client.post(
        f"/api/v1/reviews/{match_id}/decision",
        json={
            "human_decision": "NO_MATCH",
            "correction": "Different patients based on date of birth.",
        },
        headers=headers,
    )

    assert decision_response.status_code == 200

    review_id = decision_response.json()["review_id"]

    # 5. Submit feedback for the completed review
    feedback_response = client.post(
        f"/api/v1/reviews/{review_id}/feedback",
        json={
            "feedback_type": "AI_ERROR",
            "feedback_text": (
                "The AI should give greater importance "
                "to conflicting dates of birth."
            ),
        },
        headers=headers,
    )

    assert feedback_response.status_code == 201

    feedback_data = feedback_response.json()

    assert feedback_data["review_id"] == review_id
    assert feedback_data["feedback_type"] == "AI_ERROR"
    assert feedback_data["feedback_text"] is not None

    # 6. Retrieve feedback
    retrieval_response = client.get(
        f"/api/v1/reviews/{review_id}/feedback",
        headers=headers,
    )

    assert retrieval_response.status_code == 200

    retrieved_items = retrieval_response.json()["items"]

    assert len(retrieved_items) == 1
    assert retrieved_items[0]["feedback_id"] == feedback_data["feedback_id"]
    assert retrieved_items[0]["feedback_type"] == "AI_ERROR"

    # 7. Verify feedback persistence in the test database
    stored_feedback = (
        db_session.query(FeedbackRecord)
        .filter(FeedbackRecord.review_id == UUID(review_id))
        .first()
    )

    assert stored_feedback is not None
    assert stored_feedback.feedback_text == (
        "The AI should give greater importance "
        "to conflicting dates of birth."
    )

def test_ai_no_match_result_persists_correctly(
    db_session, reviewer_token, monkeypatch
):
    """Verify AI-generated NO_MATCH results are returned and persisted correctly."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # 1. Create two independent Concord patients with conflicting identifiers
    patient_a = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    patient_b = ConcordPatient(
        first_name="Bob",
        last_name="Different",
        date_of_birth=date(1995, 5, 15),
        gender="male",
    )

    db_session.add_all([patient_a, patient_b])
    db_session.flush()

    # 2. Create source records from two different hospitals
    source_a_id = uuid4()
    source_b_id = uuid4()

    db_session.add_all([
        PatientSource(
            source_record_id=source_a_id,
            concord_patient_id=patient_a.concord_patient_id,
            source_system="Hospital_A",
            source_patient_id=f"A-{source_a_id}",
        ),
        PatientSource(
            source_record_id=source_b_id,
            concord_patient_id=patient_b.concord_patient_id,
            source_system="Hospital_B",
            source_patient_id=f"B-{source_b_id}",
        ),
    ])
    db_session.commit()

    # 3. Mock AI matching to return NO_MATCH
    def mock_run_patient_matching(patient_a, patient_b):
        return {
            "match_result": "NO_MATCH",
            "confidence": 0.97,
            "comparison": {
                "first_name": {"match": False},
                "last_name": {"match": False},
                "date_of_birth": {"match": False},
                "gender": {"match": False},
            },
            "llm_reason": "Multiple demographic identifiers conflict.",
            "evidence": [
                "First and last names differ.",
                "Dates of birth differ.",
                "Gender values differ.",
            ],
        }

    monkeypatch.setattr(
        "app.api.v1.matching.run_patient_matching",
        mock_run_patient_matching,
    )

    # 4. Execute the actual FastAPI matching endpoint
    response = client.post(
        "/api/v1/matching/run",
        json={
            "patient_a_id": str(source_a_id),
            "patient_b_id": str(source_b_id),
        },
        headers=headers,
    )

    assert response.status_code == 200

    result = response.json()

    # 5. Verify the API response
    assert result["decision"] == "NO_MATCH"
    assert result["confidence"] == 0.97
    assert set(result["conflicting_fields"]) == {
        "first_name", "last_name", "date_of_birth", "gender"
    }
    assert result["matched_fields"] == []

    # 6. Verify the result was persisted in the database
    stored_result = (
        db_session.query(MatchResult)
        .filter(
            MatchResult.match_result_id == UUID(result["match_result_id"])
        )
        .first()
    )

    assert stored_result is not None
    assert stored_result.decision == "NO_MATCH"
    assert stored_result.confidence == 0.97
    assert set(stored_result.conflicting_fields) == {
        "first_name", "last_name", "date_of_birth", "gender"
    }
    assert stored_result.matched_fields == []

def test_ai_match_result_persists_correctly(
    db_session, reviewer_token, monkeypatch
):
    """Verify AI-generated MATCH results are returned and persisted correctly."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}

    # 1. Create two independent Concord patients
    patient_a = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    patient_b = ConcordPatient(
        first_name="Alice",
        last_name="Example",
        date_of_birth=date(1980, 1, 1),
        gender="female",
    )

    db_session.add_all([patient_a, patient_b])
    db_session.flush()

    # 2. Create source records from two different hospitals
    source_a_id = uuid4()
    source_b_id = uuid4()

    db_session.add_all([
        PatientSource(
            source_record_id=source_a_id,
            concord_patient_id=patient_a.concord_patient_id,
            source_system="Hospital_A",
            source_patient_id=f"A-{source_a_id}",
        ),
        PatientSource(
            source_record_id=source_b_id,
            concord_patient_id=patient_b.concord_patient_id,
            source_system="Hospital_B",
            source_patient_id=f"B-{source_b_id}",
        ),
    ])
    db_session.commit()

    # 3. Mock AI matching to return MATCH
    def mock_run_patient_matching(patient_a, patient_b):
        return {
            "match_result": "MATCH",
            "confidence": 0.98,
            "comparison": {
                "first_name": {"match": True},
                "last_name": {"match": True},
                "date_of_birth": {"match": True},
                "gender": {"match": True},
            },
            "llm_reason": "All key demographic identifiers match.",
            "evidence": ["Names, date of birth, and gender match."],
        }

    monkeypatch.setattr(
        "app.api.v1.matching.run_patient_matching",
        mock_run_patient_matching,
    )

    # 4. Execute the actual FastAPI matching endpoint
    response = client.post(
        "/api/v1/matching/run",
        json={
            "patient_a_id": str(source_a_id),
            "patient_b_id": str(source_b_id),
        },
        headers=headers,
    )

    assert response.status_code == 200

    result = response.json()

    # 5. Verify the API response
    assert result["decision"] == "MATCH"
    assert result["confidence"] == 0.98
    assert set(result["matched_fields"]) == {
        "first_name", "last_name", "date_of_birth", "gender"
    }
    assert result["conflicting_fields"] == []

    # 6. Verify the result was persisted in the database
    stored_result = (
        db_session.query(MatchResult)
        .filter(
            MatchResult.match_result_id == UUID(result["match_result_id"])
        )
        .first()
    )

    assert stored_result is not None
    assert stored_result.decision == "MATCH"
    assert stored_result.confidence == 0.98
    assert set(stored_result.matched_fields) == {
        "first_name", "last_name", "date_of_birth", "gender"
    }
    assert stored_result.conflicting_fields == []

# ---------------------------------------------------------------------------
# STEP 4: TAMPER-EVIDENT AUDIT TRAIL TESTS
# ---------------------------------------------------------------------------


def test_audit_hash_chain_and_verification(admin_token):
    """Verify cryptographic hash chaining and tamper-evident detection."""
    from app.core import audit as _audit_module

    headers = {"Authorization": f"Bearer {admin_token}"}

    # Seed at least one audit event to ensure the log is non-empty
    record_audit_event(
        user="admin@concord.health",
        action="Test audit event A",
        resource="test",
        category="Access",
        result="Success",
    )
    record_audit_event(
        user="admin@concord.health",
        action="Test audit event B",
        resource="test",
        category="Configuration",
        result="Success",
    )

    # 1. Verify endpoint confirms integrity
    resp = client.get("/api/v1/audit/verify", headers=headers)
    assert resp.status_code == 200
    v = resp.json()
    assert v["verified"] is True
    assert v["total_events"] >= 2

    # 2. Events endpoint returns events (newest first)
    events_resp = client.get("/api/v1/audit/?limit=50", headers=headers)
    assert events_resp.status_code == 200
    events = events_resp.json()
    assert len(events) >= 2

    # 3. The internal log is chronological — verify chronological hash chain
    # get_audit_events() returns newest-first; reverse to get chronological order
    chronological = list(reversed(events))
    for i in range(1, len(chronological)):
        prev = chronological[i - 1]
        curr = chronological[i]
        assert curr["previous_hash"] == prev["record_hash"], (
            f"Hash chain broken at index {i}: "
            f"expected {prev['record_hash']}, got {curr['previous_hash']}"
        )

    # 4. Verify tamper detection: mutate a record hash directly in the database
    from app.models.audit import AuditEvent

    db = TestingSessionLocal()
    try:
        first_event = db.query(AuditEvent).order_by(AuditEvent.id.asc()).first()
        assert first_event is not None
        original_hash = first_event.record_hash
        first_event.record_hash = "0" * 63 + "f"  # corrupt hash
        db.commit()
        try:
            verified, _, err = verify_audit_integrity()
            assert verified is False
            assert err is not None
        finally:
            first_event.record_hash = original_hash  # restore
            db.commit()
    finally:
        db.close()

    # 5. Restored integrity
    verified_again, _, _ = verify_audit_integrity()
    assert verified_again is True
