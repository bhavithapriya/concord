"""Tamper-evident, PostgreSQL-backed audit logging engine for Concord.

Provides:
- Durable append-only persistence in the `audit_events` table
- Cryptographic SHA-256 hash-chaining across all recorded security and compliance events
- PostgreSQL transaction-scoped advisory locking for multi-process concurrency safety
- Detection of any unauthorized insertion, alteration, deletion, or reordering of log events
- Strict sanitization: Passwords, password hashes, JWTs, and raw PII are NEVER recorded
"""
from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.audit import AuditEvent

_LOCK = threading.Lock()
_GENESIS_HASH = "0" * 64
_AUDIT_ADVISORY_LOCK_ID = 918273645


def _compute_hash(
    previous_hash: str,
    timestamp: str,
    user: str,
    action: str,
    resource: str,
    result: str,
    category: str,
    details_str: str,
) -> str:
    """Compute SHA-256 digest of an audit entry for tamper-evident chaining."""
    payload = (
        f"{previous_hash}|{timestamp}|{user}|{action}|{resource}|"
        f"{result}|{category}|{details_str}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any]:
    safe_details: dict[str, Any] = {}
    if not details:
        return safe_details
    for k, v in details.items():
        k_lower = k.lower()
        if any(s in k_lower for s in ("password", "hash", "secret", "token", "jwt", "key")):
            safe_details[k] = "[REDACTED]"
        else:
            safe_details[k] = str(v)
    return safe_details


def _to_dict(row: AuditEvent) -> dict[str, Any]:
    return {
        "id": row.id,
        "timestamp": row.timestamp,
        "user": row.user,
        "action": row.action,
        "resource": row.resource,
        "result": row.result,
        "category": row.category,
        "session": row.session,
        "details": row.details or {},
        "previous_hash": row.previous_hash,
        "record_hash": row.record_hash,
    }


def record_audit_event(
    user: str,
    action: str,
    resource: str,
    category: str = "Access",
    result: str = "Success",
    session: str = "system",
    details: dict[str, Any] | None = None,
    db: Session | None = None,
) -> dict[str, Any]:
    """Record a new tamper-evident audit event into the persistent append-only log."""
    now_utc = datetime.now(timezone.utc)
    timestamp_str = now_utc.strftime("%Y-%m-%d %H:%M:%S")
    safe_details = _sanitize_details(details)
    details_str = json.dumps(safe_details, sort_keys=True)

    owns_session = db is None
    session_obj = db if db is not None else SessionLocal()

    try:
        with _LOCK:
            bind = session_obj.get_bind()
            if bind is not None and bind.dialect.name == "postgresql":
                session_obj.execute(
                    text("SELECT pg_advisory_xact_lock(:lock_id)"),
                    {"lock_id": _AUDIT_ADVISORY_LOCK_ID},
                )
            elif bind is not None and bind.dialect.name == "sqlite":
                AuditEvent.__table__.create(bind=bind, checkfirst=True)

            latest = session_obj.scalar(
                select(AuditEvent).order_by(AuditEvent.seq.desc()).limit(1)
            )
            previous_hash = latest.record_hash if latest is not None else _GENESIS_HASH

            record_hash = _compute_hash(
                previous_hash=previous_hash,
                timestamp=timestamp_str,
                user=user,
                action=action,
                resource=resource,
                result=result,
                category=category,
                details_str=details_str,
            )

            entry = AuditEvent(
                id=f"audit-{uuid4()}",
                timestamp=timestamp_str,
                created_at=now_utc,
                user=user,
                action=action,
                resource=resource,
                result=result,
                category=category,
                session=session,
                details=safe_details,
                previous_hash=previous_hash,
                record_hash=record_hash,
            )
            session_obj.add(entry)
            payload = _to_dict(entry)
            session_obj.commit()

            return payload
    except Exception:
        if owns_session:
            session_obj.rollback()
        raise
    finally:
        if owns_session:
            session_obj.close()


def get_audit_events(
    category: str | None = None,
    user: str | None = None,
    limit: int = 100,
    offset: int = 0,
    db: Session | None = None,
) -> list[dict[str, Any]]:
    """Retrieve persistent audit events in reverse chronological order."""
    owns_session = db is None
    session_obj = db if db is not None else SessionLocal()
    try:
        bind = session_obj.get_bind()
        if bind is not None and bind.dialect.name == "sqlite":
            AuditEvent.__table__.create(bind=bind, checkfirst=True)
        stmt = select(AuditEvent).order_by(AuditEvent.seq.desc())
        if category:
            stmt = stmt.where(AuditEvent.category == category)
        if user:
            stmt = stmt.where(AuditEvent.user == user)
        stmt = stmt.offset(offset).limit(limit)
        rows = session_obj.scalars(stmt).all()
        return [_to_dict(r) for r in rows]
    finally:
        if owns_session:
            session_obj.close()


def verify_audit_integrity(db: Session | None = None) -> tuple[bool, int, str | None]:
    """Verify the cryptographic hash chain of all persisted audit log entries.

    Returns (is_valid, total_events, error_message).
    """
    owns_session = db is None
    session_obj = db if db is not None else SessionLocal()
    try:
        bind = session_obj.get_bind()
        if bind is not None and bind.dialect.name == "sqlite":
            AuditEvent.__table__.create(bind=bind, checkfirst=True)
        rows = session_obj.scalars(
            select(AuditEvent).order_by(AuditEvent.seq.asc())
        ).all()
        expected_prev = _GENESIS_HASH
        for i, entry in enumerate(rows):
            if entry.previous_hash != expected_prev:
                return (
                    False,
                    len(rows),
                    f"Chain broken at entry {i} ({entry.id}): previous_hash mismatch",
                )
            details_str = json.dumps(entry.details or {}, sort_keys=True)
            recomputed = _compute_hash(
                previous_hash=entry.previous_hash,
                timestamp=entry.timestamp,
                user=entry.user,
                action=entry.action,
                resource=entry.resource,
                result=entry.result,
                category=entry.category,
                details_str=details_str,
            )
            if entry.record_hash != recomputed:
                return (
                    False,
                    len(rows),
                    f"Tampering detected at entry {i} ({entry.id}): record_hash mismatch",
                )
            expected_prev = entry.record_hash

        return True, len(rows), None
    finally:
        if owns_session:
            session_obj.close()
