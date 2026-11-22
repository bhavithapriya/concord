import os

import pytest
import requests

from fhir.hapi_client import HAPI_FHIR_BASE_URL

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-only-secret-key-never-use-outside-tests",
)


@pytest.fixture(autouse=True)
def require_hapi_for_integration(request):
    if request.node.get_closest_marker("integration") is None:
        return

    try:
        response = requests.get(
            f"{HAPI_FHIR_BASE_URL}/metadata",
            headers={"Accept": "application/fhir+json"},
            timeout=2,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        message = f"HAPI FHIR is unavailable at {HAPI_FHIR_BASE_URL}: {exc}"
        if os.getenv("HAPI_REQUIRED", "").lower() in {"1", "true", "yes"}:
            pytest.fail(message)
        pytest.skip(
            message
        )
