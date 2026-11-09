from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.app.api.v1.matching import create_test_match_result
from backend.app.models.patient_source import PatientSource
from backend.app.schemas.matching import MatchingRequest


class FakeQuery:
    def __init__(self, records):
        self.records = records

    def filter(self, _criterion):
        return self

    def all(self):
        return self.records


class FakeSession:
    def __init__(self, source_records):
        self.source_records = source_records
        self.query_index = 0
        self.added = []
        self.commit_count = 0

    def query(self, model):
        assert model is PatientSource
        records = self.source_records[self.query_index]
        self.query_index += 1
        return FakeQuery(records)

    def add(self, instance):
        self.added.append(instance)

    def commit(self):
        self.commit_count += 1

    def refresh(self, instance):
        if not getattr(instance, "match_result_id", None):
            instance.match_result_id = uuid4()


def source_record(concord_patient_id):
    return PatientSource(
        source_record_id=uuid4(),
        concord_patient_id=concord_patient_id,
        source_system="hospital",
        source_patient_id=f"source-{uuid4()}",
    )


def test_test_result_returns_400_when_source_identity_is_missing():
    patient_a_id, patient_b_id = uuid4(), uuid4()
    db = FakeSession([[], [source_record(patient_b_id)]])

    with pytest.raises(HTTPException) as exc_info:
        create_test_match_result(
            MatchingRequest(
                patient_a_id=patient_a_id,
                patient_b_id=patient_b_id,
            ),
            db,
        )

    assert exc_info.value.status_code == 400
    assert "created through ingestion" in exc_info.value.detail
    assert db.added == []
    assert db.commit_count == 0


@pytest.mark.parametrize("ambiguous_side", ["a", "b"])
def test_test_result_returns_409_when_source_identity_is_ambiguous(
    ambiguous_side,
):
    patient_a_id, patient_b_id = uuid4(), uuid4()
    patient_a_sources = [source_record(patient_a_id)]
    patient_b_sources = [source_record(patient_b_id)]
    if ambiguous_side == "a":
        patient_a_sources.append(source_record(patient_a_id))
    else:
        patient_b_sources.append(source_record(patient_b_id))
    db = FakeSession([patient_a_sources, patient_b_sources])

    with pytest.raises(HTTPException) as exc_info:
        create_test_match_result(
            MatchingRequest(
                patient_a_id=patient_a_id,
                patient_b_id=patient_b_id,
            ),
            db,
        )

    assert exc_info.value.status_code == 409
    assert "Ambiguous source identity" in exc_info.value.detail
    assert db.added == []
    assert db.commit_count == 0


def test_test_result_uses_unique_source_records():
    patient_a_id, patient_b_id = uuid4(), uuid4()
    source_a = source_record(patient_a_id)
    source_b = source_record(patient_b_id)
    db = FakeSession([[source_a], [source_b]])

    response = create_test_match_result(
        MatchingRequest(
            patient_a_id=patient_a_id,
            patient_b_id=patient_b_id,
        ),
        db,
    )

    assert len(db.added) == 1
    match_result = db.added[0]
    assert match_result.source_a_record_id == source_a.source_record_id
    assert match_result.source_b_record_id == source_b.source_record_id
    assert response.patient_a_id == patient_a_id
    assert response.patient_b_id == patient_b_id
    assert response.decision == "REVIEW"
    assert db.commit_count == 1
