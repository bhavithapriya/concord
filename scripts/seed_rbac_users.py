"""
Seed Concord RBAC test users for E2E testing.

Creates one user for each of the four Concord roles if they don't
already exist. Safe to re-run — existing users are skipped.

Usage:
    cd /concord-repo-root
    python scripts/seed_rbac_users.py
"""

import os
import sys
from pathlib import Path

# Add backend to Python path so app packages resolve.
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from app.core.database import SessionLocal
from app.core.password import hash_password
from app.models.user import User

SEED_USERS = [
    {
        "email": "admin@concord.local",
        "password": "Concord@Admin1",
        "is_admin": True,
        "role": "Administrator",
        "is_active": True,
    },
    {
        "email": "reviewer@concord.local",
        "password": "Concord@Review1",
        "is_admin": False,
        "role": "Clinical Reviewer",
        "is_active": True,
    },
    {
        "email": "operator@concord.local",
        "password": "Concord@Operator1",
        "is_admin": False,
        "role": "Interoperability Operator",
        "is_active": True,
    },
    {
        "email": "auditor@concord.local",
        "password": "Concord@Audit1",
        "is_admin": False,
        "role": "Auditor",
        "is_active": True,
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        created = 0
        skipped = 0
        for spec in SEED_USERS:
            existing = db.query(User).filter(User.email == spec["email"]).first()
            if existing:
                # Ensure role column is correct (idempotent).
                if existing.role != spec["role"]:
                    existing.role = spec["role"]
                    existing.is_admin = spec["is_admin"]
                    db.add(existing)
                    print(f"  UPDATED  {spec['email']}  role={spec['role']}")
                else:
                    print(f"  EXISTS   {spec['email']}  role={existing.effective_role}")
                skipped += 1
            else:
                user = User(
                    email=spec["email"],
                    hashed_password=hash_password(spec["password"]),
                    is_admin=spec["is_admin"],
                    role=spec["role"],
                    is_active=spec["is_active"],
                )
                db.add(user)
                print(f"  CREATED  {spec['email']}  role={spec['role']}")
                created += 1

        db.commit()
        print(f"\nDone — {created} created, {skipped} already existed.")

    except Exception as exc:
        db.rollback()
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
