from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import delete, select

from app.core.audit import get_audit_events, record_audit_event, verify_audit_integrity
from app.core.database import SessionLocal
from app.models.audit import AuditEvent


@pytest.fixture()
def clean_pg_audit():
    db = SessionLocal()
    try:
        db.execute(delete(AuditEvent))
        db.commit()
        yield
    finally:
        db.execute(delete(AuditEvent))
        db.commit()
        db.close()


def test_pg_persistence_pagination_and_secret_redaction(clean_pg_audit):
    e1 = record_audit_event(
        user="admin@concord.test",
        action="User login",
        resource="auth",
        category="Access",
        result="Success",
        details={"password": "SecretPassword123!", "jwt_token": "eyJ...", "role": "Administrator"},
    )
    e2 = record_audit_event(
        user="reviewer@concord.test",
        action="Review decision",
        resource="match-1",
        category="Review decision",
        result="Success",
    )

    assert e1["details"]["password"] == "[REDACTED]"
    assert e1["details"]["jwt_token"] == "[REDACTED]"
    assert e1["details"]["role"] == "Administrator"

    # Simulate fresh session / restart
    page1 = get_audit_events(limit=1, offset=0)
    page2 = get_audit_events(limit=1, offset=1)
    assert len(page1) == 1
    assert len(page2) == 1
    assert page1[0]["id"] == e2["id"]
    assert page2[0]["id"] == e1["id"]

    ok, total, err = verify_audit_integrity()
    assert ok is True
    assert total == 2
    assert err is None


def test_pg_concurrent_writes_preserve_hash_chain(clean_pg_audit):
    def _worker(i: int):
        return record_audit_event(
            user=f"worker-{i}@concord.test",
            action="Concurrent write",
            resource=f"res-{i}",
            category="Access",
            result="Success",
        )

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_worker, range(16)))

    assert len(results) == 16
    ok, total, err = verify_audit_integrity()
    assert ok is True
    assert total == 16
    assert err is None


def test_pg_tamper_and_delete_detection(clean_pg_audit):
    record_audit_event(user="u1", action="A1", resource="r1")
    e2 = record_audit_event(user="u2", action="A2", resource="r2")
    record_audit_event(user="u3", action="A3", resource="r3")

    db = SessionLocal()
    try:
        row = db.scalar(select(AuditEvent).where(AuditEvent.id == e2["id"]))
        assert row is not None
        row.action = "TAMPERED"
        db.commit()

        ok, total, err = verify_audit_integrity()
        assert ok is False
        assert total == 3
        assert err is not None and "Tampering detected" in err

        # Delete middle row -> chain break
        db.delete(row)
        db.commit()

        ok2, total2, err2 = verify_audit_integrity()
        assert ok2 is False
        assert total2 == 2
        assert err2 is not None and "Chain broken" in err2
    finally:
        db.close()
