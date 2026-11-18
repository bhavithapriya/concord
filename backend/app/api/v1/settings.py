"""System settings and configuration API router.

Enforces:
- Admin-only configuration changes (RBAC)
- Ordinary reviewers rejected with HTTP 403 Forbidden
- Audit logging of all configuration changes
"""
from __future__ import annotations

import threading

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.audit import record_audit_event
from app.core.security import get_current_active_user, get_current_admin_user
from app.models.user import User

router = APIRouter(
    prefix="/settings",
    tags=["Settings"],
    dependencies=[Depends(get_current_active_user)],
)

_LOCK = threading.Lock()
_THRESHOLDS = {
    "match": 0.85,
    "reject": 0.50,
    "term": 0.90,
}


class ThresholdsModel(BaseModel):
    match: float = Field(ge=0.0, le=1.0, description="Auto-match threshold (0.0 to 1.0)")
    reject: float = Field(ge=0.0, le=1.0, description="Auto-reject threshold (0.0 to 1.0)")
    term: float = Field(ge=0.0, le=1.0, description="Terminology mapping confidence threshold")
    note: str | None = Field(default=None, description="Administrative change justification")


class ThresholdsResponse(BaseModel):
    match: float
    reject: float
    term: float


@router.get("/thresholds", response_model=ThresholdsResponse)
def get_thresholds(
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve current AI decision thresholds."""
    with _LOCK:
        return ThresholdsResponse(**_THRESHOLDS)


@router.put("/thresholds", response_model=ThresholdsResponse)
def update_thresholds(
    payload: ThresholdsModel,
    admin_user: User = Depends(get_current_admin_user),
):
    """Admin-only: Update AI matching and terminology thresholds.

    Ordinary reviewers / non-admins are rejected with HTTP 403 Forbidden.
    """
    if payload.reject > payload.match:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reject threshold cannot exceed match threshold",
        )

    with _LOCK:
        _THRESHOLDS["match"] = payload.match
        _THRESHOLDS["reject"] = payload.reject
        _THRESHOLDS["term"] = payload.term

    record_audit_event(
        user=admin_user.email,
        action="Thresholds updated",
        resource="settings/thresholds",
        category="Configuration",
        result="Success",
        details={
            "match": payload.match,
            "reject": payload.reject,
            "term": payload.term,
            "note": payload.note or "",
        },
    )

    return ThresholdsResponse(
        match=_THRESHOLDS["match"],
        reject=_THRESHOLDS["reject"],
        term=_THRESHOLDS["term"],
    )
