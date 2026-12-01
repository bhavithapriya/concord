from __future__ import annotations

import concurrent.futures

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.audit import get_audit_events, verify_audit_integrity
from app.core.base import Base
from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.models.user import User


@pytest.fixture
def users_client():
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
    seeded = {}
    for email, role in [
        ("admin1@concord.test", "Administrator"),
        ("admin2@concord.test", "Administrator"),
        ("reviewer@concord.test", "Clinical Reviewer"),
        ("operator@concord.test", "Interoperability Operator"),
        ("auditor@concord.test", "Auditor"),
    ]:
        u = User(
            email=email,
            hashed_password=hash_password("InitPass123!"),
            role=role,
            is_active=True,
            is_admin=(role == "Administrator"),
        )
        db.add(u)
        db.flush()
        seeded[email] = u.id
    db.commit()
    db.close()

    with TestClient(app) as client:
        yield client, seeded

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _login(client: TestClient, email: str, password: str = "InitPass123!") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_four_roles_rbac_on_users_endpoints(users_client):
    client, seeded = users_client
    target_id = seeded["reviewer@concord.test"]

    for email in ("reviewer@concord.test", "operator@concord.test", "auditor@concord.test"):
        h = _login(client, email)
        assert client.get("/api/v1/users/", headers=h).status_code == 403
        assert client.get(f"/api/v1/users/{target_id}", headers=h).status_code == 403
        assert (
            client.post(
                "/api/v1/users/",
                headers=h,
                json={"email": "x@concord.test", "password": "Password123!", "role": "Auditor"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/users/{target_id}",
                headers=h,
                json={"email": "new@concord.test"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/users/{target_id}/role",
                headers=h,
                json={"role": "Auditor"},
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/v1/users/{target_id}/status",
                headers=h,
                json={"is_active": False},
            ).status_code
            == 403
        )
        assert (
            client.post(
                f"/api/v1/users/{target_id}/reset-password",
                headers=h,
                json={"new_password": "NewPassword123!"},
            ).status_code
            == 403
        )


def test_user_crud_profile_role_status_reset_and_audit(users_client):
    client, _ = users_client
    admin_h = _login(client, "admin1@concord.test")

    # Create user
    c_res = client.post(
        "/api/v1/users/",
        headers=admin_h,
        json={
            "email": "newop@concord.test",
            "password": "StrongPassword1!",
            "role": "Interoperability Operator",
            "is_active": True,
        },
    )
    assert c_res.status_code == 201
    created = c_res.json()
    assert "hashed_password" not in created
    assert "password" not in created
    uid = created["id"]

    # Duplicate email rejected
    dup_res = client.post(
        "/api/v1/users/",
        headers=admin_h,
        json={
            "email": "newop@concord.test",
            "password": "StrongPassword1!",
            "role": "Auditor",
        },
    )
    assert dup_res.status_code == 409

    # Profile PATCH rejects role/is_active fields
    forbid_res = client.patch(
        f"/api/v1/users/{uid}",
        headers=admin_h,
        json={"email": "renamed@concord.test", "role": "Administrator"},
    )
    assert forbid_res.status_code == 422

    # Valid profile PATCH
    p_res = client.patch(
        f"/api/v1/users/{uid}",
        headers=admin_h,
        json={"email": "renamed@concord.test"},
    )
    assert p_res.status_code == 200
    assert p_res.json()["email"] == "renamed@concord.test"

    # Role update
    r_res = client.patch(
        f"/api/v1/users/{uid}/role",
        headers=admin_h,
        json={"role": "Auditor"},
    )
    assert r_res.status_code == 200
    assert r_res.json()["role"] == "Auditor"

    old_token_headers = _login(client, "renamed@concord.test", "StrongPassword1!")
    assert client.get("/api/v1/auth/me", headers=old_token_headers).status_code == 200

    # Reset password & verify login with new password (old fails, old JWT revoked)
    pw_res = client.post(
        f"/api/v1/users/{uid}/reset-password",
        headers=admin_h,
        json={"new_password": "ResetPassword99!"},
    )
    assert pw_res.status_code == 200
    assert "ResetPassword99!" not in pw_res.text

    # Previous JWT must be rejected (401) after token_version increment
    assert client.get("/api/v1/auth/me", headers=old_token_headers).status_code == 401

    old_login = client.post(
        "/api/v1/auth/login",
        data={"username": "renamed@concord.test", "password": "StrongPassword1!"},
    )
    assert old_login.status_code == 401
    _login(client, "renamed@concord.test", "ResetPassword99!")

    # Deactivate & verify login blocked
    s_res = client.patch(
        f"/api/v1/users/{uid}/status",
        headers=admin_h,
        json={"is_active": False},
    )
    assert s_res.status_code == 200
    assert s_res.json()["is_active"] is False

    inactive_login = client.post(
        "/api/v1/auth/login",
        data={"username": "renamed@concord.test", "password": "ResetPassword99!"},
    )
    assert inactive_login.status_code == 403

    # Verify audit events recorded without secret leakage
    events = client.get("/api/v1/audit/?category=Users&limit=20", headers=admin_h).json()
    actions = {e["action"] for e in events}
    assert {"USER_CREATED", "USER_PROFILE_UPDATED", "USER_ROLE_UPDATED", "USER_PASSWORD_RESET", "USER_STATUS_UPDATED"} <= actions
    assert all("ResetPassword99!" not in str(e) and "StrongPassword1!" not in str(e) for e in events)
    verified, _, err = verify_audit_integrity()
    assert verified, err


def test_self_protection_and_last_admin_protection(users_client):
    client, seeded = users_client
    admin1_h = _login(client, "admin1@concord.test")
    admin2_h = _login(client, "admin2@concord.test")
    admin1_id = seeded["admin1@concord.test"]
    admin2_id = seeded["admin2@concord.test"]

    # Self-protection
    assert (
        client.patch(
            f"/api/v1/users/{admin1_id}/role",
            headers=admin1_h,
            json={"role": "Auditor"},
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/v1/users/{admin1_id}/status",
            headers=admin1_h,
            json={"is_active": False},
        ).status_code
        == 400
    )

    # Concurrent attempts by admin1 and admin2 to demote each other
    def _demote(target_id: str, headers: dict[str, str]) -> int:
        return client.patch(
            f"/api/v1/users/{target_id}/role",
            headers=headers,
            json={"role": "Auditor"},
        ).status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_demote, admin2_id, admin1_h)
        f2 = pool.submit(_demote, admin1_id, admin2_h)
        r1, r2 = f1.result(), f2.result()

    # Exactly one succeeds and the second is blocked by last-admin protection
    assert sorted([r1, r2]) in ([200, 400], [200, 403])
    survivor_h = admin1_h if r1 == 200 else admin2_h
    admins = [
        u
        for u in client.get("/api/v1/users/", headers=survivor_h).json()
        if u["role"] == "Administrator" and u["is_active"]
    ]
    assert len(admins) == 1



def test_login_success_failure_and_inactive_audit_events(users_client):
    client, _ = users_client
    admin_h = _login(client, "admin1@concord.test")

    # Invalid credentials
    bad_pw = client.post(
        "/api/v1/auth/login",
        data={"username": "admin1@concord.test", "password": "WrongPassword!"},
    )
    assert bad_pw.status_code == 401

    # Inactive user
    c_res = client.post(
        "/api/v1/users/",
        headers=admin_h,
        json={
            "email": "inactive.audit@concord.test",
            "password": "StrongPassword1!",
            "role": "Auditor",
            "is_active": False,
        },
    )
    assert c_res.status_code == 201
    inact = client.post(
        "/api/v1/auth/login",
        data={"username": "inactive.audit@concord.test", "password": "StrongPassword1!"},
    )
    assert inact.status_code == 403

    events = client.get("/api/v1/audit/?category=Access&limit=20", headers=admin_h).json()
    actions = {(e["action"], e["result"]) for e in events}
    assert ("LOGIN_SUCCESS", "Success") in actions
    assert ("LOGIN_FAILED", "Failed") in actions
    assert ("LOGIN_FAILED", "Denied") in actions
    serialized = str(events)
    assert "WrongPassword!" not in serialized
    assert "StrongPassword1!" not in serialized
