from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_active_user,
    get_current_user,
    get_password_hash,
    hash_password,
    verify_password,
)
from app.models.user import VALID_ROLES, User
from app.schemas.auth import LoginRequest, Token, UserLogin, UserRead

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Authenticate with email + password, return a JWT access token."""
    actor = (form_data.username or "").strip().lower() or "unknown"
    user = db.query(User).filter(User.email == form_data.username).first()
    # Use the same error for unknown user and wrong password to avoid enumeration.
    if not user or not verify_password(form_data.password, user.hashed_password):
        record_audit_event(
            user=actor,
            action="LOGIN_FAILED",
            resource="auth/login",
            category="Access",
            result="Failed",
            details={"reason": "invalid_credentials"},
            db=db,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        record_audit_event(
            user=user.email,
            action="LOGIN_FAILED",
            resource="auth/login",
            category="Access",
            result="Denied",
            details={"reason": "inactive_account"},
            db=db,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )
    if user.effective_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User role is not recognized",
        )
    # sub is the user UUID string — never the email or the password hash.
    access_token = create_access_token(data={"sub": user.id, "tv": user.token_version})
    record_audit_event(
        user=user.email,
        action="LOGIN_SUCCESS",
        resource="auth/login",
        category="Access",
        result="Success",
        details={"role": user.effective_role},
        db=db,
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserRead)
def read_me(current_user: User = Depends(get_current_active_user)):
    """Return the authenticated user's public profile."""
    if current_user.effective_role not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User role is not recognized",
        )
    return UserRead(
        id=current_user.id,
        email=current_user.email,
        is_active=current_user.is_active,
        is_admin=current_user.is_admin,
        role=current_user.effective_role,
    )
