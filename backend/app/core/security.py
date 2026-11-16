import os
from datetime import datetime, timedelta
from typing import Optional

from pwdlib import PasswordHasher
from jose import JWTError, jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User

# Argon2 password hasher (pwdlib defaults to Argon2)
pwd_hasher = PasswordHasher()

# JWT configuration – secrets are read from environment at runtime
def _get_jwt_settings():
    secret_key = os.getenv("JWT_SECRET_KEY")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    if not secret_key:
        raise RuntimeError("JWT_SECRET_KEY is not set")
    return secret_key, algorithm, expire_minutes


def hash_password(password: str) -> str:
    """Return Argon2 hash of the plain password."""
    return pwd_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Validate a password against its Argon2 hash."""
    try:
        return pwd_hasher.verify(hashed_password, plain_password)
    except Exception:
        return False


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT token embedding *data* (e.g. user id)."""
    secret_key, algorithm, default_exp = _get_jwt_settings()
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=default_exp)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, secret_key, algorithm=algorithm)


def get_current_user(
    token: str = Depends(auth2_scheme), db: Session = Depends(get_db)
) -> User:
    secret_key, algorithm, _ = _get_jwt_settings()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_exception
    return user
