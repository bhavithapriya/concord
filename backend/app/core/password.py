from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a password against an Argon2id hash."""
    try:
        return _password_hasher.verify(hashed, plain)
    except (VerificationError, InvalidHashError):
        return False


BACKEND = "argon2"
