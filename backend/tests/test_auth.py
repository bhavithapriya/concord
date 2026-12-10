import os
import sys
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(element, compiler, **kw):
    return "JSON"

# Ensure the project root is on PYTHONPATH
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_root)

os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-jwt-secret-key-configured-with-at-least-32-characters-for-testing",
)

# Import the FastAPI app
from app.main import app
from app.core.base import Base
from app.core.database import get_db
from app.core.security import get_password_hash, create_access_token
from app.models.user import User

# Create a SQLite in-memory test database
SQLALCHEMY_DATABASE_URL = "sqlite+pysqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override the get_db dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Create all tables (including audit_events)
Base.metadata.create_all(bind=engine)

client = TestClient(app)

@pytest.fixture
def test_user():
    db = TestingSessionLocal()
    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("securepassword"),
        is_active=True,
        is_admin=False,
    )
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        yield user
    finally:
        db.rollback()
        db.query(User).filter(User.email == "test@example.com").delete()
        db.commit()
        db.close()

def test_login_success(test_user):
    response = client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "securepassword"},
    )
    assert response.status_code == 200
    json = response.json()
    assert "access_token" in json
    assert json["token_type"] == "bearer"

def test_me_endpoint(test_user):
    # login first
    login_resp = client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "securepassword"},
    )
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    data = me_resp.json()
    assert data["email"] == test_user.email
    assert data["id"] == test_user.id

def test_protected_route_requires_auth(test_user):
    # patients route is protected
    resp = client.get("/api/v1/patients/", headers={})
    assert resp.status_code == 401

def test_inactive_user_cannot_access(test_user):
    db = TestingSessionLocal()
    user = db.query(User).filter(User.id == test_user.id).first()
    user.is_active = False
    db.commit()
    db.close()

    login_resp = client.post(
        "/api/v1/auth/login",
        data={
            "username": test_user.email,
            "password": "securepassword",
        },
    )

    assert login_resp.status_code == 403
    assert login_resp.json()["detail"] == "Inactive user account"



def test_login_rejects_incorrect_password(test_user):
    response = client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_rejects_unknown_email():
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "unknown@example.com", "password": "securepassword"},
    )
    assert response.status_code == 401


def test_expired_jwt_is_rejected(test_user):
    token = create_access_token(
        data={"sub": str(test_user.id), "tv": test_user.token_version},
        expires_delta=timedelta(seconds=-1),
    )
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_malformed_jwt_is_rejected(test_user):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )
    assert response.status_code == 401


def test_password_hash_is_never_exposed(test_user):
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "securepassword"},
    )
    token = login_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert "hashed_password" not in response.json()
    assert "password" not in response.json()


def test_authenticated_user_can_access_protected_route(test_user):
    token = create_access_token(data={"sub": str(test_user.id), "tv": test_user.token_version})

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == test_user.email
