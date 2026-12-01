"""Audit trail API router for Concord.

Provides:
- Tamper-evident audit log query endpoints
- Hash-chain verification endpoint
- Role-protected access: Restricted strictly to authenticated administrators (RBAC)
  Ordinary reviewers are rejected with HTTP 403 Forbidden.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.audit import get_audit_events, verify_audit_integrity
from app.core.database import get_db
from app.core.security import require_roles
from app.models.user import User
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/audit",
    tags=["Audit"],
    dependencies=[Depends(require_roles("Administrator", "Auditor"))],
)


class AuditEventResponse(BaseModel):
    id: str
    timestamp: str
    user: str
    action: str
    resource: str
    result: str
    category: str
    session: str
    details: dict[str, Any] | None = None
    previous_hash: str | None = None
    record_hash: str | None = None


class AuditVerificationResponse(BaseModel):
    verified: bool
    total_events: int
    error: str | None = None


@router.get("/", response_model=list[AuditEventResponse])
def list_audit_events(
    category: str | None = Query(default=None, description="Filter by event category"),
    user: str | None = Query(default=None, description="Filter by user email/identifier"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator", "Auditor")),
):
    """Admin-only: Retrieve tamper-evident audit events (newest first).
    
    Ordinary reviewers / non-admins are rejected with HTTP 403 Forbidden.
    """
    return get_audit_events(
        category=category,
        user=user,
        limit=limit,
        offset=offset,
        db=db,
    )


@router.get("/verify", response_model=AuditVerificationResponse)
def verify_audit_log_integrity(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator", "Auditor")),
):
    """Admin-only: Verify cryptographic hash-chain integrity of the audit trail.
    
    Ordinary reviewers / non-admins are rejected with HTTP 403 Forbidden.
    """
    valid, count, err = verify_audit_integrity(db=db)
    return AuditVerificationResponse(
        verified=valid,
        total_events=count,
        error=err,
    )
