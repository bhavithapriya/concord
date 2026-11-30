"""
End-to-End Workflow Integration Tests for Concord (Phase 3).

Verifies the complete pipeline:
Hospital A/B Data Ingestion -> Patient Identity Resolution (LangGraph AI Agent)
-> Human Review -> Canonical Identity Merge -> NO_MATCH without merging
-> FHIR Export & Mocked HAPI Submission -> Protection against exporting unresolved identities.
"""

from datetime import date
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import Depends
from fastapi.testclient import TestClient

from app.core.base import Base
from app.core.database import get_db
from app.core.security import get_current_active_user
from app.main import app

from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.match_result import MatchResult
from app.models.review_record import ReviewRecord
from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
    VitalSign,
)
from app.schemas.common_patient import (
    CommonPatient,
    Condition as CommonCondition,
    Encounter as CommonEncounter,
    Medication as CommonMedication,
    Observation as CommonObservation,
    Procedure as CommonProcedure,
    VitalSigns as CommonVitalSigns,
    Allergy as CommonAllergy,
)
from app.services.workflow_service import (
    ingest_hospital_data,
    resolve_patient_identity,
    complete_human_review,
    export_patient_to_fhir,
)
from app.services.patient_mapper import db_patient_to_common_patient
from app.api.v1 import fhir as fhir_api


from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"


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
def workflow_db():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    event.listen(
        engine,
        "connect",
        lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"),
    )

    Base.metadata.create_all(engine, tables=TABLES)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def workflow_client(workflow_db):
    def override_get_db():
        yield workflow_db

    class DummyUser:
        id = uuid4()
        email = "workflow_tester@concord.health"
        is_active = True
        is_admin = True
        role = "Administrator"

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_active_user] = lambda: DummyUser()

    client = TestClient(app, raise_server_exceptions=True)
    try:
        yield client
    finally:
        app.dependency_overrides.clear()


def test_e2e_ingestion_matching_review_canonical_fhir(workflow_db, monkeypatch):
    """
    Complete E2E happy path:
    1. Ingest Hospital A patient with clinical records.
    2. Ingest Hospital B patient with complementary clinical records.
    3. Run AI matching (mocked returning REVIEW).
    4. Approve via Human Review (MATCH decision).
    5. Verify Canonical Identity merged demographics and clinical records.
    6. Export Canonical Patient to FHIR R4 and verify submission to HAPI.
    """
    db = workflow_db

    patient_a = CommonPatient(
        source_patient_id="HOSP-A-E2E-001",
        first_name="Falak",
        last_name="Puri",
        middle_name="P",
        date_of_birth=date(1989, 1, 25),
        gender="female",
        phone="7201859626",
        email="falak.puri@example.com",
        encounters=[
            CommonEncounter(
                type="inpatient",
                status="finished",
                encounter_date=date(2025, 7, 25),
                reason="Dizziness",
            )
        ],
        conditions=[
            CommonCondition(
                diagnosis="Dizziness and Giddiness",
                code="R42",
                status="active",
            )
        ],
        medications=[
            CommonMedication(
                medication="Sertraline",
                code="312961",
                dose="50",
                unit="mg",
                status="active",
            )
        ],
    )

    patient_b = CommonPatient(
        source_patient_id="HOSP-B-E2E-201",
        first_name="Falak",
        last_name="Puri",
        middle_name="P",
        date_of_birth=date(1989, 1, 25),
        gender="female",
        phone="7201859626",
        address="H.No. 136, Mittal Chowk",
        postal_code="764750",
        observations=[
            CommonObservation(
                test="Total Cholesterol",
                code="2093-3",
                value=171.4,
                unit="mg/dL",
            )
        ],
        vital_signs=[
            CommonVitalSigns(
                blood_pressure="116/86",
                heart_rate=96.0,
                temperature=37.4,
            )
        ],
        procedures=[
            CommonProcedure(
                procedure="Chest X-ray",
                code="71651007",
                procedure_date=date(2025, 7, 25),
                status="completed",
            )
        ],
    )

    # 1 & 2. Ingest Hospital A and Hospital B
    res_a = ingest_hospital_data(db, "hospital_a", [patient_a])
    res_b = ingest_hospital_data(db, "hospital_b", [patient_b])

    assert res_a["imported_count"] == 1
    assert res_b["imported_count"] == 1

    source_a_id = res_a["source_records"][0]["source_record_id"]
    source_b_id = res_b["source_records"][0]["source_record_id"]

    source_a = db.get(PatientSource, source_a_id)
    source_b = db.get(PatientSource, source_b_id)
    orig_a_concord_id = source_a.concord_patient_id
    orig_b_concord_id = source_b.concord_patient_id
    assert orig_a_concord_id != orig_b_concord_id

    # 3. AI matching returns REVIEW
    def mock_ai_matching(common_a, common_b):
        return {
            "patient_a": common_a.model_dump(mode="json"),
            "patient_b": common_b.model_dump(mode="json"),
            "comparison": {"first_name": {"match": True}, "last_name": {"match": True}},
            "evidence": ["Exact name and DOB match"],
            "match_result": "REVIEW",
            "confidence": 0.88,
            "llm_reason": "High demographic similarity with address difference",
            "final_decision": None,
            "awaiting_human_review": True,
            "review_status": "PENDING",
        }

    monkeypatch.setattr(
        "app.services.workflow_service.run_patient_matching",
        mock_ai_matching,
    )

    matching_res = resolve_patient_identity(db, source_a_id, source_b_id)
    assert matching_res["decision"] == "REVIEW"
    assert matching_res["confidence"] == 0.88
    match_result_id = matching_res["match_result_id"]

    # 4. Human Review approves as MATCH
    review_res = complete_human_review(
        db,
        match_result_id=match_result_id,
        human_decision="MATCH",
        reviewer_email="clinical_reviewer@concord.health",
        correction="Confirmed single patient across both hospitals",
    )

    canonical_concord_id = review_res["linked_concord_patient_id"]
    assert canonical_concord_id == orig_a_concord_id

    # 5. Verify Canonical Patient identity
    db.expire_all()
    canonical_patient = db.get(ConcordPatient, canonical_concord_id)
    assert canonical_patient is not None
    # Duplicate patient B was deleted
    assert db.get(ConcordPatient, orig_b_concord_id) is None

    # Both hospital sources now point to canonical patient
    sources = (
        db.query(PatientSource)
        .filter(PatientSource.concord_patient_id == canonical_concord_id)
        .all()
    )
    assert len(sources) == 2
    assert {s.source_system for s in sources} == {"hospital_a", "hospital_b"}

    # Demographics merged from B onto A
    assert canonical_patient.address == "H.No. 136, Mittal Chowk"
    assert canonical_patient.postal_code == "764750"

    # Clinical records from both hospitals merged under canonical_concord_id
    assert db.query(Encounter).filter(Encounter.concord_patient_id == canonical_concord_id).count() == 1
    assert db.query(Condition).filter(Condition.concord_patient_id == canonical_concord_id).count() == 1
    assert db.query(Medication).filter(Medication.concord_patient_id == canonical_concord_id).count() == 1
    assert db.query(Observation).filter(Observation.concord_patient_id == canonical_concord_id).count() == 1
    assert db.query(VitalSign).filter(VitalSign.concord_patient_id == canonical_concord_id).count() == 1
    assert db.query(Procedure).filter(Procedure.concord_patient_id == canonical_concord_id).count() == 1

    # 6. FHIR Export
    hapi_called = False

    def mock_hapi(bundle):
        nonlocal hapi_called
        hapi_called = True
        return {
            "resourceType": "Bundle",
            "type": "transaction-response",
            "entry": [
                {
                    "response": {
                        "status": "201 Created",
                        "location": f"{entry['resource']['resourceType']}/{entry['resource']['id']}/_history/1",
                    }
                }
                for entry in bundle["entry"]
            ],
        }

    monkeypatch.setattr(
        "app.services.workflow_service.execute_transaction_bundle",
        mock_hapi,
    )

    fhir_res = export_patient_to_fhir(db, canonical_concord_id, submit_to_hapi=True)
    assert hapi_called is True
    assert fhir_res["concord_patient_id"] == canonical_concord_id
    assert fhir_res["resource_count"] >= 7

    # Verify FHIR Patient contains BOTH hospital identifiers
    fhir_patient = fhir_res["resources"][0]
    assert fhir_patient["resourceType"] == "Patient"
    systems = {i["system"] for i in fhir_patient["identifier"]}
    assert "https://concord.health/identifiers/source/hospital-a" in systems
    assert "https://concord.health/identifiers/source/hospital-b" in systems


def test_no_match_retains_separate_identities_and_never_merges(workflow_db, monkeypatch):
    """Verify that NO_MATCH leaves both patients completely separate."""
    db = workflow_db

    p_a = CommonPatient(
        source_patient_id="HOSP-A-DIFF-001",
        first_name="Ramesh",
        last_name="Gupta",
        date_of_birth=date(1975, 4, 10),
        gender="male",
    )
    p_b = CommonPatient(
        source_patient_id="HOSP-B-DIFF-002",
        first_name="Suresh",
        last_name="Verma",
        date_of_birth=date(1982, 9, 15),
        gender="male",
    )

    res_a = ingest_hospital_data(db, "hospital_a", [p_a])
    res_b = ingest_hospital_data(db, "hospital_b", [p_b])

    source_a_id = res_a["source_records"][0]["source_record_id"]
    source_b_id = res_b["source_records"][0]["source_record_id"]

    source_a = db.get(PatientSource, source_a_id)
    source_b = db.get(PatientSource, source_b_id)
    concord_a = source_a.concord_patient_id
    concord_b = source_b.concord_patient_id

    def mock_no_match(a, b):
        return {
            "comparison": {},
            "evidence": ["Distinct identities"],
            "match_result": "NO_MATCH",
            "confidence": 0.05,
            "llm_reason": "Completely different demographics",
        }

    monkeypatch.setattr(
        "app.services.workflow_service.run_patient_matching",
        mock_no_match,
    )

    res = resolve_patient_identity(db, source_a_id, source_b_id)
    assert res["decision"] == "NO_MATCH"
    assert res["linked_concord_patient_id"] is None

    # Verify both Concord patients still exist independently
    db.expire_all()
    assert db.get(ConcordPatient, concord_a) is not None
    assert db.get(ConcordPatient, concord_b) is not None
    assert db.get(PatientSource, source_a_id).concord_patient_id == concord_a
    assert db.get(PatientSource, source_b_id).concord_patient_id == concord_b


def test_fhir_export_rejects_unresolved_or_pending_review_identities(workflow_db, monkeypatch):
    """
    Verify FHIR export protection:
    If a patient has an unresolved REVIEW match result, FHIR export must reject it with 409 Conflict.
    """
    db = workflow_db

    p_a = CommonPatient(
        source_patient_id="HOSP-A-PENDING-001",
        first_name="Anita",
        last_name="Desai",
        date_of_birth=date(1991, 3, 20),
        gender="female",
    )
    p_b = CommonPatient(
        source_patient_id="HOSP-B-PENDING-002",
        first_name="Anita",
        last_name="Desai",
        date_of_birth=date(1991, 3, 20),
        gender="female",
    )

    res_a = ingest_hospital_data(db, "hospital_a", [p_a])
    res_b = ingest_hospital_data(db, "hospital_b", [p_b])

    source_a_id = res_a["source_records"][0]["source_record_id"]
    source_b_id = res_b["source_records"][0]["source_record_id"]
    patient_a_concord_id = res_a["source_records"][0]["concord_patient_id"]

    # Create pending REVIEW match result
    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=source_a_id,
        source_b_record_id=source_b_id,
        decision="REVIEW",
        confidence=0.72,
        matched_fields=["first_name", "last_name", "date_of_birth"],
        conflicting_fields=["phone"],
        terminology_mappings=[],
        reason="Needs human review",
    )
    db.add(match_result)
    db.commit()

    # Attempting to export patient_a_concord_id directly via service must raise ValueError
    with pytest.raises(ValueError, match="pending human review"):
        export_patient_to_fhir(db, patient_a_concord_id, submit_to_hapi=False)


def test_sources_listing_api_and_fhir_api_rejection(workflow_client, workflow_db):
    """
    API Level tests:
    - GET /api/v1/patients/sources/list returns Hospital A/B sources
    - POST /api/v1/fhir/convert/{patient_id} rejects pending-review patient with 409
    """
    client = workflow_client
    db = workflow_db

    p_a = CommonPatient(
        source_patient_id="HOSP-A-API-001",
        first_name="Sunil",
        last_name="Kapur",
        date_of_birth=date(1985, 8, 12),
        gender="male",
    )
    p_b = CommonPatient(
        source_patient_id="HOSP-B-API-002",
        first_name="Sunil",
        last_name="Kapur",
        date_of_birth=date(1985, 8, 12),
        gender="male",
    )

    res_a = ingest_hospital_data(db, "hospital_a", [p_a])
    res_b = ingest_hospital_data(db, "hospital_b", [p_b])

    source_a_id = res_a["source_records"][0]["source_record_id"]
    source_b_id = res_b["source_records"][0]["source_record_id"]
    patient_a_id = res_a["source_records"][0]["concord_patient_id"]

    # Test GET /api/v1/patients/sources/list
    response = client.get("/api/v1/patients/sources/list")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2
    sources_by_sys = {item["source_system"]: item["source_patient_id"] for item in data}
    assert "HOSP-A-API-001" in sources_by_sys.values()
    assert "HOSP-B-API-002" in sources_by_sys.values()

    # Create unreviewed match result
    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=source_a_id,
        source_b_record_id=source_b_id,
        decision="REVIEW",
        confidence=0.78,
        matched_fields=["first_name", "last_name"],
        conflicting_fields=[],
        terminology_mappings=[],
        reason="Pending clinical review",
    )
    db.add(match_result)
    db.commit()

    # Test POST /api/v1/fhir/convert/{patient_id} with pending review returns 409
    fhir_resp = client.post(f"/api/v1/fhir/convert/{patient_a_id}")
    assert fhir_resp.status_code == 409
    assert "pending human review" in fhir_resp.json()["detail"]
