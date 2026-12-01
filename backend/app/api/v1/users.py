from __future__ import annotations

import threading

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import hash_password, require_roles
from app.models.user import User
from app.schemas.users import (
    UserAdminRead,
    UserCreate,
    UserPasswordReset,
    UserProfileUpdate,
    UserRoleUpdate,
    UserStatusUpdate,
)

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    dependencies=[Depends(require_roles("Administrator"))],
)

_ADMIN_MUTATION_LOCK = threading.Lock()


def _to_admin_read(user: User) -> UserAdminRead:
    return UserAdminRead(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        is_admin=user.is_admin,
        role=user.effective_role,
        created_at=user.created_at,
    )


def _lock_active_admins(db: Session) -> list[User]:
    """Lock all active Administrator rows for transactional last-admin checks."""
    stmt = (
        select(User)
        .where(
            User.is_active.is_(True),
            or_(User.is_admin.is_(True), User.role == "Administrator"),
        )
        .order_by(User.id.asc())
        .with_for_update()
    )
    return list(db.scalars(stmt).all())


@router.post("/", response_model=UserAdminRead, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    normalized_email = str(payload.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    user = User(
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_admin=(payload.role == "Administrator"),
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    record_audit_event(
        user=current_user.email,
        action="USER_CREATED",
        resource=f"user:{user.id}",
        category="Users",
        result="Success",
        db=db,
        details={
            "actor_user_id": current_user.id,
            "target_user_id": user.id,
            "role": user.effective_role,
            "is_active": user.is_active,
        },
    )
    return _to_admin_read(user)


@router.get("/", response_model=list[UserAdminRead])
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    users = list(db.scalars(select(User).order_by(User.created_at.asc())).all())
    return [_to_admin_read(u) for u in users]


@router.get("/{user_id}", response_model=UserAdminRead)
def get_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return _to_admin_read(user)


@router.patch("/{user_id}", response_model=UserAdminRead)
def update_user_profile(
    user_id: str,
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    new_email = str(payload.email).strip().lower()
    if new_email != user.email:
        conflict = db.scalar(select(User).where(User.email == new_email))
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            )

    prev_email = user.email
    user.email = new_email
    db.commit()
    db.refresh(user)

    record_audit_event(
        user=current_user.email,
        action="USER_PROFILE_UPDATED",
        resource=f"user:{user.id}",
        category="Users",
        result="Success",
        db=db,
        details={
            "actor_user_id": current_user.id,
            "target_user_id": user.id,
            "previous_email": prev_email,
            "new_email": user.email,
        },
    )
    return _to_admin_read(user)


@router.patch("/{user_id}/role", response_model=UserAdminRead)
def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot modify their own role",
        )

    with _ADMIN_MUTATION_LOCK:
        active_admins = _lock_active_admins(db)
        user = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        prev_role = user.effective_role
        if (
            prev_role == "Administrator"
            and user.is_active
            and payload.role != "Administrator"
        ):
            remaining = [a for a in active_admins if a.id != user.id]
            if not remaining:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot demote the last active Administrator",
                )

        user.role = payload.role
        user.is_admin = payload.role == "Administrator"
        db.commit()
        db.refresh(user)

    record_audit_event(
        user=current_user.email,
        action="USER_ROLE_UPDATED",
        resource=f"user:{user.id}",
        category="Users",
        result="Success",
        db=db,
        details={
            "actor_user_id": current_user.id,
            "target_user_id": user.id,
            "previous_role": prev_role,
            "new_role": user.effective_role,
        },
    )
    return _to_admin_read(user)


@router.patch("/{user_id}/status", response_model=UserAdminRead)
def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    if user_id == current_user.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account",
        )

    with _ADMIN_MUTATION_LOCK:
        active_admins = _lock_active_admins(db)
        user = db.scalar(select(User).where(User.id == user_id).with_for_update())
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        prev_active = user.is_active
        if prev_active and not payload.is_active and user.effective_role == "Administrator":
            remaining = [a for a in active_admins if a.id != user.id]
            if not remaining:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot deactivate the last active Administrator",
                )

        user.is_active = payload.is_active
        db.commit()
        db.refresh(user)

    record_audit_event(
        user=current_user.email,
        action="USER_STATUS_UPDATED",
        resource=f"user:{user.id}",
        category="Users",
        result="Success",
        db=db,
        details={
            "actor_user_id": current_user.id,
            "target_user_id": user.id,
            "previous_is_active": prev_active,
            "new_is_active": user.is_active,
        },
    )
    return _to_admin_read(user)


@router.post("/{user_id}/reset-password")
def reset_user_password(
    user_id: str,
    payload: UserPasswordReset,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("Administrator")),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    user.hashed_password = hash_password(payload.new_password)
    user.token_version = (user.token_version or 1) + 1
    db.commit()

    record_audit_event(
        user=current_user.email,
        action="USER_PASSWORD_RESET",
        resource=f"user:{user.id}",
        category="Users",
        result="Success",
        db=db,
        details={
            "actor_user_id": current_user.id,
            "target_user_id": user.id,
        },
    )
    return {"detail": "Password reset successfully"}
