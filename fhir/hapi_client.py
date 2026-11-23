import os

import requests


HAPI_FHIR_BASE_URL = os.getenv(
    "HAPI_FHIR_BASE_URL",
    "http://localhost:8080/fhir",
).rstrip("/")


FHIR_HEADERS = {
    "Content-Type": "application/fhir+json",
    "Accept": "application/fhir+json",
}


def create_patient(fhir_patient: dict) -> dict:
    """Create a Patient resource in HAPI FHIR."""

    response = requests.post(
        f"{HAPI_FHIR_BASE_URL}/Patient",
        json=fhir_patient,
        headers=FHIR_HEADERS,
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI returned {response.status_code}: {response.text}"
        )

    return response.json()


def get_patient(patient_id: str) -> dict:
    """Retrieve a Patient resource by ID."""

    response = requests.get(
        f"{HAPI_FHIR_BASE_URL}/Patient/{patient_id}",
        headers={"Accept": "application/fhir+json"},
        timeout=30,
    )

    response.raise_for_status()
    return response.json()


def create_resource(resource_type: str, resource: dict) -> dict:
    """Create an individual FHIR resource."""

    if not resource_type:
        raise ValueError("Resource type cannot be empty")

    response = requests.post(
        f"{HAPI_FHIR_BASE_URL}/{resource_type}",
        json=resource,
        headers=FHIR_HEADERS,
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI returned {response.status_code}: {response.text}"
        )

    return response.json()


def create_bundle(bundle: dict) -> dict:
    """
    Create a Bundle resource in HAPI FHIR.

    This stores the Bundle itself.
    It does not execute a transaction Bundle.
    """

    if bundle.get("resourceType") != "Bundle":
        raise ValueError("Expected a FHIR Bundle")

    response = requests.post(
        f"{HAPI_FHIR_BASE_URL}/Bundle",
        json=bundle,
        headers=FHIR_HEADERS,
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI returned {response.status_code}: {response.text}"
        )

    return response.json()


def execute_transaction_bundle(bundle: dict) -> dict:
    """
    Execute a FHIR R4 transaction Bundle.

    Unlike create_bundle(), this submits the Bundle
    to the FHIR server base endpoint.

    Each entry must contain:
        resource
        request.method
        request.url
    """

    if bundle.get("resourceType") != "Bundle":
        raise ValueError("Expected a FHIR Bundle")

    if bundle.get("type") != "transaction":
        raise ValueError(
            "Bundle type must be 'transaction'"
        )

    entries = bundle.get("entry", [])

    if not entries:
        raise ValueError(
            "Transaction Bundle must contain at least one entry"
        )

    for index, entry in enumerate(entries, start=1):

        if not entry.get("resource"):
            raise ValueError(
                f"Bundle entry {index} is missing its resource"
            )

        request_info = entry.get("request", {})

        if not request_info.get("method"):
            raise ValueError(
                f"Bundle entry {index} is missing request.method"
            )

        if not request_info.get("url"):
            raise ValueError(
                f"Bundle entry {index} is missing request.url"
            )

    response = requests.post(
        HAPI_FHIR_BASE_URL,
        json=bundle,
        headers=FHIR_HEADERS,
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI transaction failed: "
            f"{response.status_code}: {response.text}"
        )

    result = response.json()

    if result.get("resourceType") != "Bundle":
        raise RuntimeError(
            "Unexpected response: HAPI did not return a Bundle"
        )

    return result


def get_resource_count(resource_type: str) -> int:
    """
    Retrieve the total number of a specific FHIR resource
    stored in the HAPI FHIR server.
    """

    if not resource_type:
        raise ValueError("Resource type cannot be empty")

    response = requests.get(
        f"{HAPI_FHIR_BASE_URL}/{resource_type}",
        params={"_summary": "count"},
        headers={"Accept": "application/fhir+json"},
        timeout=15,
    )

    response.raise_for_status()

    bundle = response.json()

    if bundle.get("resourceType") != "Bundle":
        raise RuntimeError(
            f"Unexpected HAPI response for {resource_type}"
        )

    return int(bundle.get("total", 0))