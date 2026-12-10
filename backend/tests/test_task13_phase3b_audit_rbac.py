"""Isolated test suite for Task 13 Phase 3B: Fix T-04 (Restrict Audit Endpoints to Administrators).

Verifies RBAC enforcement on audit endpoints:
1. Unauthenticated access to audit list -> 401 Unauthorized
2. Unauthenticated access to audit integrity verification -> 401 Unauthorized
3. Ordinary reviewer access to audit list -> 403 Forbidden
4. Ordinary reviewer access to audit integrity verification -> 403 Forbidden
5. Administrator access to audit list -> 200 OK
6. Administrator access to audit integrity verification -> 200 OK
"""
import os
import sys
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

from app.core.audit import record_audit_event
from app.core.base import Base
from app.core.database import get_db
from app.core.security import create_access_token, get_password_hash
from app.main import app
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
        email="audit_admin@concord.health",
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
        email="audit_reviewer@concord.health",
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


# ===========================================================================
# RBAC TESTS
# ===========================================================================

def test_unauthenticated_access_to_audit_list_rejected():
    """1. Unauthenticated request to GET /api/v1/audit/ must return 401 Unauthorized."""
    resp = client.get("/api/v1/audit/")
    assert resp.status_code == 401
    assert "not authenticated" in resp.text.lower() or "credentials" in resp.text.lower()


def test_unauthenticated_access_to_audit_verify_rejected():
    """2. Unauthenticated request to GET /api/v1/audit/verify must return 401 Unauthorized."""
    resp = client.get("/api/v1/audit/verify")
    assert resp.status_code == 401
    assert "not authenticated" in resp.text.lower() or "credentials" in resp.text.lower()


def test_ordinary_reviewer_access_to_audit_list_forbidden(reviewer_token):
    """3. Ordinary reviewer (is_admin=False) to GET /api/v1/audit/ must return 403 Forbidden."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    resp = client.get("/api/v1/audit/", headers=headers)
    assert resp.status_code == 403
    assert "not permitted" in resp.json()["detail"].lower()


def test_ordinary_reviewer_access_to_audit_verify_forbidden(reviewer_token):
    """4. Ordinary reviewer (is_admin=False) to GET /api/v1/audit/verify must return 403 Forbidden."""
    headers = {"Authorization": f"Bearer {reviewer_token}"}
    resp = client.get("/api/v1/audit/verify", headers=headers)
    assert resp.status_code == 403
    assert "not permitted" in resp.json()["detail"].lower()


def test_administrator_access_to_audit_list_allowed(admin_token):
    """5. Administrator (is_admin=True) to GET /api/v1/audit/ must return 200 OK."""
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Seed an event
    record_audit_event(
        user="audit_admin@concord.health",
        action="Admin audit trail access check",
        resource="system",
        category="Access",
        result="Success",
    )

    resp = client.get("/api/v1/audit/", headers=headers)
    assert resp.status_code == 200
    events = resp.json()
    assert isinstance(events, list)
    assert len(events) >= 1
    assert "record_hash" in events[0]
    assert "previous_hash" in events[0]


def test_administrator_access_to_audit_verify_allowed(admin_token):
    """6. Administrator (is_admin=True) to GET /api/v1/audit/verify must return 200 OK."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    resp = client.get("/api/v1/audit/verify", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["verified"] is True
    assert data["total_events"] >= 1
