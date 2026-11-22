
import pytest
from uuid import uuid4

from fastapi import HTTPException

from app.models.patient_source import PatientSource
from app.schemas.common_patient import CommonPatient
from app.schemas.matching import MatchingRequest
from app.api.v1 import matching


class FakeQuery:
    def __init__(self, record):
        self.record = record

    def filter(self, _criterion):
        return self

    def first(self):
        return self.record


class FakeSession:
    def __init__(self, source_a, source_b):
        self.records = [source_a, source_b]
        self.query_index = 0
        self.added = []
        self.commit_count = 0
        self.rollback_count = 0

    def query(self, model):
        assert model is PatientSource
        record = self.records[self.query_index]
        self.query_index += 1
        return FakeQuery(record)

    def add(self, instance):
        self.added.append(instance)

    def commit(self):
        self.commit_count += 1

    def rollback(self):
        self.rollback_count += 1

    def refresh(self, instance):
        pass


def create_source_record(source_system="Hospital_A"):
    return PatientSource(
        source_record_id=uuid4(),
        concord_patient_id=uuid4(),
        source_system=source_system,
        source_patient_id=f"PAT-{uuid4()}",
    )


def test_matching_run_converts_patients_and_saves_result(monkeypatch):
    source_a = create_source_record()
    source_b = create_source_record("Hospital_B")

    db = FakeSession(source_a, source_b)

    common_a = CommonPatient(
        source_patient_id=source_a.source_patient_id,
        concord_patient_id=str(source_a.concord_patient_id),
        first_name="Ada",
        last_name="Lovelace",
        date_of_birth="1815-12-10",
        gender="female",
    )

    common_b = CommonPatient(
        source_patient_id=source_b.source_patient_id,
        concord_patient_id=str(source_b.concord_patient_id),
        first_name="Ada",
        last_name="Lovelace",
        date_of_birth="1815-12-10",
        gender="female",
    )

    mapper_calls = []

    def fake_mapper(session, source_record):
        mapper_calls.append(source_record)

        if source_record.source_record_id == source_a.source_record_id:
            return common_a

        return common_b

    ai_calls = []

    def fake_ai_matching(patient_a, patient_b):
        ai_calls.append((patient_a, patient_b))

        return {
            "match_result": "REVIEW",
            "confidence": 0.85,
            "comparison": {
                "first_name": {"match": True},
                "date_of_birth": {"match": True},
                "address": {"match": False},
            },
            "evidence": ["Names and dates of birth match."],
            "llm_reason": "Address requires human verification.",
        }

    monkeypatch.setattr(
        matching,
        "db_patient_to_common_patient",
        fake_mapper,
    )

    monkeypatch.setattr(
        matching,
        "run_patient_matching",
        fake_ai_matching,
    )

    response = matching.run_matching(
        MatchingRequest(
            patient_a_id=source_a.source_record_id,
            patient_b_id=source_b.source_record_id,
        ),
        db,
    )

    assert mapper_calls == [source_a, source_b]

    assert len(ai_calls) == 1
    assert ai_calls[0][0] is common_a
    assert ai_calls[0][1] is common_b
    assert isinstance(ai_calls[0][0], CommonPatient)
    assert isinstance(ai_calls[0][1], CommonPatient)

    assert len(db.added) == 1

    saved_result = db.added[0]

    assert saved_result.source_a_record_id == source_a.source_record_id
    assert saved_result.source_b_record_id == source_b.source_record_id
    assert saved_result.decision == "REVIEW"
    assert saved_result.confidence == 0.85

    assert saved_result.matched_fields == [
        "first_name",
        "date_of_birth",
    ]

    assert saved_result.conflicting_fields == ["address"]

    assert saved_result.reason == (
        "Address requires human verification.; "
        "Names and dates of birth match."
    )

    assert response.decision == "REVIEW"
    assert response.confidence == 0.85
    assert response.patient_a_id == source_a.source_record_id
    assert response.patient_b_id == source_b.source_record_id

    assert db.commit_count == 1


def test_matching_run_returns_404_when_patient_a_missing():
    source_b = create_source_record()
    db = FakeSession(None, source_b)

    with pytest.raises(HTTPException) as exc:
        matching.run_matching(
            MatchingRequest(
                patient_a_id=uuid4(),
                patient_b_id=source_b.source_record_id,
            ),
            db,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Patient A source record not found"
    assert db.added == []
    assert db.commit_count == 0


def test_matching_run_returns_404_when_patient_b_missing():
    source_a = create_source_record()
    db = FakeSession(source_a, None)

    with pytest.raises(HTTPException) as exc:
        matching.run_matching(
            MatchingRequest(
                patient_a_id=source_a.source_record_id,
                patient_b_id=uuid4(),
            ),
            db,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Patient B source record not found"
    assert db.added == []
    assert db.commit_count == 0


def test_matching_run_returns_404_when_concord_patient_missing(monkeypatch):
    source_a = create_source_record()
    source_b = create_source_record("Hospital_B")

    db = FakeSession(source_a, source_b)

    def fake_mapper(session, source_record):
        raise LookupError("Associated Concord patient not found.")

    monkeypatch.setattr(
        matching,
        "db_patient_to_common_patient",
        fake_mapper,
    )

    with pytest.raises(HTTPException) as exc:
        matching.run_matching(
            MatchingRequest(
                patient_a_id=source_a.source_record_id,
                patient_b_id=source_b.source_record_id,
            ),
            db,
        )

    assert exc.value.status_code == 404
    assert exc.value.detail == "Associated Concord patient not found."
    assert db.added == []
    assert db.commit_count == 0

def test_matching_run_handles_ai_service_failure(monkeypatch):
    source_a = create_source_record()
    source_b = create_source_record("Hospital_B")

    db = FakeSession(source_a, source_b)

    def fake_mapper(session, source_record):
        return CommonPatient(
            source_patient_id=source_record.source_patient_id,
            concord_patient_id=str(source_record.concord_patient_id),
            first_name="Ada",
            last_name="Lovelace",
            date_of_birth="1815-12-10",
            gender="female",
        )

    def fake_ai_matching(patient_a, patient_b):
        raise RuntimeError("AI service unavailable")

    monkeypatch.setattr(
        matching,
        "db_patient_to_common_patient",
        fake_mapper,
    )

    monkeypatch.setattr(
        matching,
        "run_patient_matching",
        fake_ai_matching,
    )

    with pytest.raises(HTTPException) as exc:
        matching.run_matching(
            MatchingRequest(
                patient_a_id=source_a.source_record_id,
                patient_b_id=source_b.source_record_id,
            ),
            db,
        )

    assert exc.value.status_code == 500
    assert exc.value.detail == "AI service unavailable"
    assert db.added == []
    assert db.commit_count == 0


def test_matching_run_rolls_back_when_database_commit_fails(monkeypatch):
    source_a = create_source_record()
    source_b = create_source_record("Hospital_B")

    db = FakeSession(source_a, source_b)

    def fake_mapper(session, source_record):
        return CommonPatient(
            source_patient_id=source_record.source_patient_id,
            concord_patient_id=str(source_record.concord_patient_id),
            first_name="Ada",
            last_name="Lovelace",
            date_of_birth="1815-12-10",
            gender="female",
        )

    def fake_ai_matching(patient_a, patient_b):
        return {
            "match_result": "REVIEW",
            "confidence": 0.85,
            "comparison": {"first_name": {"match": True}},
            "evidence": ["Test evidence"],
            "llm_reason": "Requires review",
        }

    def failing_commit():
        db.commit_count += 1
        raise Exception("Database commit failed")

    db.commit = failing_commit

    monkeypatch.setattr(matching, "db_patient_to_common_patient", fake_mapper)
    monkeypatch.setattr(matching, "run_patient_matching", fake_ai_matching)

    with pytest.raises(HTTPException) as exc:
        matching.run_matching(
            MatchingRequest(
                patient_a_id=source_a.source_record_id,
                patient_b_id=source_b.source_record_id,
            ),
            db,
        )

    assert exc.value.status_code == 500
    assert db.rollback_count == 1