from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, Integer, String, func

from app.core.base import Base


VALID_ROLES = (
    "Administrator",
    "Clinical Reviewer",
    "Interoperability Operator",
    "Auditor",
)


class User(Base):
    """Application user account.

    id            – UUID primary key (stored as a plain string).
    email         – unique login identifier; validated in Pydantic schemas.
    hashed_password – Argon2id hash; never stored plain.
    is_active     – when False the account is blocked (HTTP 403).
    is_admin      – administrator status for authorization.
    role          – RBAC role (Administrator, Clinical Reviewer, Interoperability Operator, Auditor).
    created_at    – set server-side at INSERT time.
    """

    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    role = Column(String(50), default="Clinical Reviewer", nullable=False)
    token_version = Column(Integer, default=1, server_default="1", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    @property
    def effective_role(self) -> str:
        if self.is_admin:
            return "Administrator"
        if self.role in VALID_ROLES:
            return self.role
        if self.role is None:
            return "Clinical Reviewer"
        return "Unrecognized"

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.effective_role})>"
