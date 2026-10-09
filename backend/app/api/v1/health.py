from fastapi import APIRouter

from backend.app.core.database import test_database_connection

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/health/db")
def database_health_check() -> dict[str, str]:
    test_database_connection()
    return {"database": "connected"}