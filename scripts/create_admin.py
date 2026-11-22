#!/usr/bin/env python
"""Secure admin-account creation script.

Usage
-----
    python scripts/create_admin.py

The script prompts for an email address and password interactively.
It connects to the PostgreSQL database configured in the environment
(DATABASE_URL) and creates a user with is_admin=True.

Environment variables required
-------------------------------
    DATABASE_URL   – PostgreSQL connection string.

The script never prints plaintext passwords or hash values.
Run this script manually from the project root directory; it is intentionally
NOT exposed as an HTTP endpoint.
"""

import getpass
import os
import sys

# Ensure the backend package is importable when the script is run from the
# project root: ``python scripts/create_admin.py``
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from dotenv import load_dotenv

load_dotenv()

# Validate that JWT_SECRET_KEY is set before importing security (it raises
# on import if the key is missing).
if not os.getenv("JWT_SECRET_KEY"):
    print("ERROR: JWT_SECRET_KEY is not set in the environment.", file=sys.stderr)
    sys.exit(1)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.password import hash_password
from app.models.user import User


def main() -> None:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("ERROR: DATABASE_URL is not configured.", file=sys.stderr)
        sys.exit(1)

    print("Concord – create administrator account")
    print("--------------------------------------")

    email = input("Email address: ").strip().lower()
    if not email or "@" not in email:
        print("ERROR: Invalid email address.", file=sys.stderr)
        sys.exit(1)

    password = getpass.getpass("Password (min 12 characters): ")
    if len(password) < 12:
        print("ERROR: Password must be at least 12 characters long.", file=sys.stderr)
        sys.exit(1)

    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("ERROR: Passwords do not match.", file=sys.stderr)
        sys.exit(1)

    engine = create_engine(database_url)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"ERROR: An account with the email '{email}' already exists.", file=sys.stderr)
            sys.exit(1)

        hashed = hash_password(password)
        # Clear the plaintext password from memory as soon as possible.
        del password
        del confirm

        admin = User(
            email=email,
            hashed_password=hashed,
            is_active=True,
            is_admin=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)

    print(f"Administrator account created successfully (id={admin.id}).")


if __name__ == "__main__":
    main()
