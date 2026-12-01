import os

import pytest
import requests
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles

from fhir.hapi_client import HAPI_FHIR_BASE_URL


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(element, compiler, **kw):
    """Test-only SQLite compatibility for PostgreSQL JSONB columns."""
    return "JSON"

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


@pytest.fixture(autouse=True)
def require_live_llm(request):
    if request.node.get_closest_marker("live_llm") is None:
        return

    if os.getenv("LIVE_LLM_REQUIRED", "").lower() not in {"1", "true", "yes"}:
        pytest.skip("Live LLM test skipped; set LIVE_LLM_REQUIRED=1 to run.")

