from datetime import date
from uuid import uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.base import Base
from app.core.database import get_db
from app.core.security import get_current_active_user
from app.main import app

from app.models.match_result import MatchResult
from app.models.review_record import ReviewRecord
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
    VitalSign,
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"

from app.api.v1 import fhir as fhir_api


TABLES = [
    ConcordPatient.__table__,
    PatientSource.__table__,
    MatchResult.__table__,
    ReviewRecord.__table__,
    Encounter.__table__,
    Condition.__table__,
    Medication.__table__,
    Observation.__table__,
    VitalSign.__table__,
    Procedure.__table__,
    Allergy.__table__,
]


@pytest.fixture
def fhir_client():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    event.listen(
        engine,
        "connect",
        lambda connection, _: connection.execute(
            "PRAGMA foreign_keys=ON"
        ),
    )

    Base.metadata.create_all(engine, tables=TABLES)
    factory = lambda: Session(engine)

    def override_get_db():
        with factory() as session:
            yield session

    def override_authenticated_user(
        db: Session = Depends(get_db),
    ):
        from types import SimpleNamespace
        return SimpleNamespace(id="fhir-op", email="op@concord.local", is_active=True, is_admin=False, role="Interoperability Operator")

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[
        get_current_active_user
    ] = override_authenticated_user

    client = TestClient(app, raise_server_exceptions=True)

    try:
        yield client, factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.fixture
def sample_patient(fhir_client):
    _, factory = fhir_client

    with factory() as db:
        patient = ConcordPatient(
            first_name="Ada",
            last_name="Lovelace",
            middle_name="Augusta",
            date_of_birth=date(1815, 12, 10),
            gender="female",
            phone="9876543210",
            email="ada@example.com",
        )

        db.add(patient)
        db.flush()

        db.add_all([
            PatientSource(
                concord_patient_id=patient.concord_patient_id,
                source_system="Hospital A",
                source_patient_id="A-001",
            ),
            PatientSource(
                concord_patient_id=patient.concord_patient_id,
                source_system="Hospital B",
                source_patient_id="B-001",
            ),
        ])

        db.commit()

        return str(patient.concord_patient_id)


def _successful_transaction_response(bundle):
    return {
        "resourceType": "Bundle",
        "type": "transaction-response",
        "entry": [
            {
                "response": {
                    "status": "200 OK",
                    "location": (
                        f"{entry['resource']['resourceType']}/"
                        f"{entry['resource']['id']}/_history/1"
                    ),
                }
            }
            for entry in bundle["entry"]
        ],
    }


def test_successful_fhir_export(
    fhir_client,
    sample_patient,
    monkeypatch,
):
    client, _ = fhir_client
    submitted_bundles = []

    def mock_transaction(bundle):
        submitted_bundles.append(bundle)
        return _successful_transaction_response(bundle)

    monkeypatch.setattr(
        fhir_api,
        "execute_transaction_bundle",
        mock_transaction,
    )

    response = client.post(
        f"/api/v1/fhir/convert/{sample_patient}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["concord_patient_id"] == sample_patient
    assert body["hapi_patient_id"] == sample_patient
    assert body["resource_count"] >= 1
    assert body["hapi"]["resource_count"] == body["resource_count"]

    assert len(submitted_bundles) == 1

    assert submitted_bundles[0]["resourceType"] == "Bundle"
    assert submitted_bundles[0]["type"] == "transaction"


def test_fhir_export_preserves_multiple_hospital_identifiers(
    fhir_client,
    sample_patient,
    monkeypatch,
):
    client, _ = fhir_client

    monkeypatch.setattr(
        fhir_api,
        "execute_transaction_bundle",
        _successful_transaction_response,
    )

    response = client.post(
        f"/api/v1/fhir/convert/{sample_patient}"
    )

    assert response.status_code == 200

    patient_resource = response.json()["resources"][0]

    identifiers = {
        (item["system"], item["value"])
        for item in patient_resource["identifier"]
    }

    assert (
        "https://concord.health/identifiers/patient",
        sample_patient,
    ) in identifiers

    assert (
        "https://concord.health/identifiers/source/hospital-a",
        "A-001",
    ) in identifiers

    assert (
        "https://concord.health/identifiers/source/hospital-b",
        "B-001",
    ) in identifiers


def test_invalid_fhir_resource_prevents_hapi_submission(
    fhir_client,
    sample_patient,
    monkeypatch,
):
    client, _ = fhir_client
    transaction_called = False

    def mock_invalid_validation(resource):
        return False, ["Synthetic validation failure"]

    def mock_transaction(bundle):
        nonlocal transaction_called
        transaction_called = True
        return _successful_transaction_response(bundle)

    monkeypatch.setattr(
        fhir_api,
        "validate_fhir_resource",
        mock_invalid_validation,
    )

    monkeypatch.setattr(
        fhir_api,
        "execute_transaction_bundle",
        mock_transaction,
    )

    response = client.post(
        f"/api/v1/fhir/convert/{sample_patient}"
    )

    assert response.status_code == 422
    assert "Generated FHIR resources are invalid" in (
        response.json()["detail"]["message"]
    )

    assert transaction_called is False


def test_hapi_transaction_failure_returns_502(
    fhir_client,
    sample_patient,
    monkeypatch,
):
    client, _ = fhir_client

    def mock_transaction_failure(bundle):
        raise RuntimeError("Synthetic HAPI failure")

    monkeypatch.setattr(
        fhir_api,
        "execute_transaction_bundle",
        mock_transaction_failure,
    )

    response = client.post(
        f"/api/v1/fhir/convert/{sample_patient}"
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "FHIR transaction failed in HAPI FHIR"
    )

    assert "Synthetic HAPI failure" not in response.text


def test_missing_patient_returns_404(fhir_client):
    client, _ = fhir_client

    response = client.post(
        f"/api/v1/fhir/convert/{uuid4()}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Concord patient not found"
    )