from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.core.database import test_database_connection
from app.core.security import require_roles
from fhir.hapi_client import get_resource_count

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@router.get(
    "/health/db",
    dependencies=[
        Depends(require_roles("Administrator", "Interoperability Operator"))
    ],
)
def database_health_check() -> dict[str, str]:
    test_database_connection()
    return {"database": "connected"}


@router.get(
    "/health/system",
    dependencies=[
        Depends(
            require_roles(
                "Administrator",
                "Interoperability Operator",
                "Auditor",
            )
        )
    ],
)
def system_health_check() -> dict:

    # 1. Backend status
    backend_status = "healthy"

    # 2. PostgreSQL status
    try:
        test_database_connection()
        database_status = "connected"

    except Exception:
        database_status = "unavailable"

    # 3. HAPI FHIR status
    try:
        get_resource_count("Patient")
        fhir_status = "connected"

    except Exception:
        fhir_status = "unavailable"

    # Overall system status
    statuses = [
        backend_status,
        database_status,
        fhir_status,
    ]

    if all(status in ["healthy", "connected"] for status in statuses):
        overall_status = "healthy"

    elif database_status == "unavailable" or fhir_status == "unavailable":
        overall_status = "degraded"

    else:
        overall_status = "unavailable"

    return {
        "overall_status": overall_status,
        "services": {
            "backend": backend_status,
            "database": database_status,
            "hapi_fhir": fhir_status,
        },
        "last_checked": datetime.now(timezone.utc).isoformat(),
    }