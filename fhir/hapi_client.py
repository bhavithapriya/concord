import os

import requests


HAPI_FHIR_BASE_URL = os.getenv(
    "HAPI_FHIR_BASE_URL",
    "http://localhost:8080/fhir",
).rstrip("/")


def create_patient(fhir_patient: dict) -> dict:
    response = requests.post(
        f"{HAPI_FHIR_BASE_URL}/Patient",
        json=fhir_patient,
        headers={
            "Content-Type": "application/fhir+json",
            "Accept": "application/fhir+json",
        },
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI returned {response.status_code}: {response.text}"
        )

    return response.json()


def get_patient(patient_id: str) -> dict:
    response = requests.get(
        f"{HAPI_FHIR_BASE_URL}/Patient/{patient_id}",
        headers={
            "Accept": "application/fhir+json",
        },
        timeout=30,
    )

    response.raise_for_status()
    return response.json()


def create_resource(resource_type: str, resource: dict) -> dict:
    response = requests.post(
        f"{HAPI_FHIR_BASE_URL}/{resource_type}",
        json=resource,
        headers={
            "Content-Type": "application/fhir+json",
            "Accept": "application/fhir+json",
        },
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI returned {response.status_code}: {response.text}"
        )

    return response.json()


def create_bundle(bundle: dict) -> dict:
    response = requests.post(
        f"{HAPI_FHIR_BASE_URL}/Bundle",
        json=bundle,
        headers={
            "Content-Type": "application/fhir+json",
            "Accept": "application/fhir+json",
        },
        timeout=30,
    )

    if not response.ok:
        raise RuntimeError(
            f"HAPI returned {response.status_code}: {response.text}"
        )

    return response.json()

def get_resource_count(resource_type: str) -> int:
    """
    Retrieve the total number of a specific FHIR resource
    stored in the HAPI FHIR server.
    """

    response = requests.get(
        f"{HAPI_FHIR_BASE_URL}/{resource_type}",
        params={"_summary": "count"},
        headers={
            "Accept": "application/fhir+json",
        },
        timeout=15,
    )

    response.raise_for_status()

    bundle = response.json()

    if bundle.get("resourceType") != "Bundle":
        raise RuntimeError(
            f"Unexpected HAPI response for {resource_type}"
        )

    return int(bundle.get("total", 0))