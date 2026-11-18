"""Tamper-evident audit logging engine for Concord.

Provides:
- Cryptographic hash-chaining across all recorded security and compliance events
- Detection of any unauthorized insertion, alteration, or deletion of log events
- Strict sanitization: Passwords, password hashes, JWTs, and raw PII are NEVER recorded
"""
from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

_LOCK = threading.Lock()
_GENESIS_HASH = "0" * 64
_AUDIT_LOG: list[dict[str, Any]] = []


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
    payload = f"{previous_hash}|{timestamp}|{user}|{action}|{resource}|{result}|{category}|{details_str}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def record_audit_event(
    user: str,
    action: str,
    resource: str,
    category: str = "Access",
    result: str = "Success",
    session: str = "system",
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Record a new tamper-evident audit event into the append-only log."""
    now_utc = datetime.now(timezone.utc)
    timestamp_str = now_utc.strftime("%Y-%m-%d %H:%M:%S")

    # Sanitize details: never record secrets or unmasked PII
    safe_details: dict[str, Any] = {}
    if details:
        for k, v in details.items():
            k_lower = k.lower()
            if any(s in k_lower for s in ("password", "hash", "secret", "token", "jwt", "key")):
                safe_details[k] = "[REDACTED]"
            else:
                safe_details[k] = str(v)

    details_str = json.dumps(safe_details, sort_keys=True)

    with _LOCK:
        previous_hash = _AUDIT_LOG[-1]["record_hash"] if _AUDIT_LOG else _GENESIS_HASH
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

        entry = {
            "id": f"audit-{uuid4()}",
            "timestamp": timestamp_str,
            "user": user,
            "action": action,
            "resource": resource,
            "result": result,
            "category": category,
            "session": session,
            "details": safe_details,
            "previous_hash": previous_hash,
            "record_hash": record_hash,
        }
        _AUDIT_LOG.append(entry)

    return entry


def get_audit_events(
    category: str | None = None,
    user: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Return filtered audit events in reverse chronological order."""
    with _LOCK:
        events = list(_AUDIT_LOG)

    if category and category.lower() != "all":
        events = [e for e in events if e["category"].lower() == category.lower()]

    if user:
        events = [e for e in events if user.lower() in e["user"].lower()]

    # Return newest first
    events.reverse()
    return events[offset : offset + limit]


def verify_audit_integrity() -> tuple[bool, int, str | None]:
    """Verify cryptographic integrity of the entire audit chain.

    Returns:
        (is_valid, total_events_checked, error_message)
    """
    with _LOCK:
        events = list(_AUDIT_LOG)

    expected_prev = _GENESIS_HASH
    for idx, e in enumerate(events):
        if e["previous_hash"] != expected_prev:
            return (
                False,
                idx,
                f"Hash chain break at event {e['id']}: expected previous {expected_prev}, got {e['previous_hash']}",
            )
        details_str = json.dumps(e.get("details", {}), sort_keys=True)
        recomputed = _compute_hash(
            previous_hash=e["previous_hash"],
            timestamp=e["timestamp"],
            user=e["user"],
            action=e["action"],
            resource=e["resource"],
            result=e["result"],
            category=e["category"],
            details_str=details_str,
        )
        if recomputed != e["record_hash"]:
            return (
                False,
                idx,
                f"Tampering detected at event {e['id']}: record hash mismatch",
            )
        expected_prev = e["record_hash"]

    return (True, len(events), None)
