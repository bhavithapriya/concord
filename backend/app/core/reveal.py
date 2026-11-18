"""Server-side patient data reveal grant manager.

Enforces:
- Patient-specific scoping: Reveal grants are strictly bound to BOTH (user_id, patient_id)
- Time-limited reveal grants (default 5 minutes, maximum 15 minutes)
- Mandatory justification reason
- Server-side expiration check on every access
- Patient-specific and user-specific revocation support (hide)
- Isolation per authenticated user session (other users cannot access grants)
"""
from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from typing import Any

_LOCK = threading.Lock()
# Maps (user_id, patient_id) tuple -> grant dict
_ACTIVE_REVEALS: dict[tuple[str, str], dict[str, Any]] = {}

DEFAULT_REVEAL_MINUTES = 5
MAX_REVEAL_MINUTES = 15


def grant_reveal(
    user_id: str,
    user_email: str,
    patient_id: str,
    reason: str,
    duration_minutes: int = DEFAULT_REVEAL_MINUTES,
    duration_seconds: int | None = None,
) -> dict[str, Any]:
    """Create or renew a server-side reveal grant for the specified user and patient."""
    clean_reason = reason.strip() if reason else ""
    if len(clean_reason) < 3:
        raise ValueError("A valid clinical or administrative reason is required for temporary reveal.")

    clean_patient_id = str(patient_id).strip() if patient_id else ""
    if not clean_patient_id:
        raise ValueError("A valid patient identifier is required for temporary reveal.")

    now = datetime.now(timezone.utc)
    if duration_seconds is not None:
        clamped_seconds = max(1, min(duration_seconds, MAX_REVEAL_MINUTES * 60))
        expires_at = now + timedelta(seconds=clamped_seconds)
        clamped_duration = max(1, clamped_seconds // 60)
    else:
        clamped_duration = max(1, min(duration_minutes, MAX_REVEAL_MINUTES))
        expires_at = now + timedelta(minutes=clamped_duration)

    grant = {
        "user_id": user_id,
        "user_email": user_email,
        "patient_id": clean_patient_id,
        "reason": clean_reason,
        "granted_at": now,
        "expires_at": expires_at,
        "duration_minutes": clamped_duration,
    }

    key = (str(user_id), clean_patient_id)
    with _LOCK:
        _ACTIVE_REVEALS[key] = grant

    return {
        "status": "active",
        "revealed": True,
        "patient_id": clean_patient_id,
        "reason": clean_reason,
        "duration_minutes": clamped_duration,
        "expires_at": expires_at.isoformat(),
    }


def revoke_reveal(user_id: str | None = None, patient_id: str | None = None) -> bool:
    """Revoke active reveal grant(s).
    
    - If user_id is None and patient_id is None: clears ALL grants (test cleanup).
    - If user_id and patient_id are both provided: revokes that specific patient grant.
    - If user_id is provided and patient_id is None: revokes all grants for that user.
    - If patient_id is provided and user_id is None: revokes all grants for that patient.
    """
    with _LOCK:
        if user_id is None and patient_id is None:
            _ACTIVE_REVEALS.clear()
            return True

        if user_id is not None and patient_id is not None:
            key = (str(user_id), str(patient_id))
            if key in _ACTIVE_REVEALS:
                del _ACTIVE_REVEALS[key]
                return True
            return False

        if user_id is not None and patient_id is None:
            keys_to_del = [k for k in _ACTIVE_REVEALS if k[0] == str(user_id)]
            for k in keys_to_del:
                del _ACTIVE_REVEALS[k]
            return len(keys_to_del) > 0

        if user_id is None and patient_id is not None:
            keys_to_del = [k for k in _ACTIVE_REVEALS if k[1] == str(patient_id)]
            for k in keys_to_del:
                del _ACTIVE_REVEALS[k]
            return len(keys_to_del) > 0

        return False


def is_reveal_active(user_id: str | None, patient_id: str | None = None) -> bool:
    """Return True if the user has an active, non-expired reveal grant for the specified patient."""
    if not user_id or not patient_id:
        return False
    key = (str(user_id), str(patient_id))
    now = datetime.now(timezone.utc)
    with _LOCK:
        grant = _ACTIVE_REVEALS.get(key)
        if not grant:
            return False
        if now >= grant["expires_at"]:
            del _ACTIVE_REVEALS[key]
            return False
        return True


def get_reveal_status(user_id: str | None, patient_id: str | None = None) -> dict[str, Any]:
    """Return current reveal status and remaining window for a specific user and patient."""
    if not user_id or not patient_id:
        return {
            "revealed": False,
            "patient_id": str(patient_id) if patient_id else None,
            "remaining_seconds": 0,
            "expires_at": None,
            "reason": None,
        }
    key = (str(user_id), str(patient_id))
    now = datetime.now(timezone.utc)
    with _LOCK:
        grant = _ACTIVE_REVEALS.get(key)
        if not grant:
            return {
                "revealed": False,
                "patient_id": str(patient_id),
                "remaining_seconds": 0,
                "expires_at": None,
                "reason": None,
            }
        if now >= grant["expires_at"]:
            del _ACTIVE_REVEALS[key]
            return {
                "revealed": False,
                "patient_id": str(patient_id),
                "remaining_seconds": 0,
                "expires_at": None,
                "reason": None,
            }
        remaining = int((grant["expires_at"] - now).total_seconds())
        return {
            "revealed": True,
            "patient_id": str(patient_id),
            "remaining_seconds": remaining,
            "expires_at": grant["expires_at"].isoformat(),
            "reason": grant["reason"],
        }
