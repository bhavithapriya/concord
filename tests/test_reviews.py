from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.api.v1 import reviews as reviews_api
from app.api.v1.reviews import (
    get_pending_reviews,
    get_review_feedback,
    submit_feedback,
    submit_review,
)
from app.models.match_result import MatchResult
from app.models.review_record import ReviewRecord
from app.schemas.review import FeedbackRequest, ReviewRequest


class FakeQuery:
    def __init__(self, value):
        self.value = value

    def filter(self, _criterion):
        return self

    def first(self):
        return self.value


class FakeSession:
    def __init__(self, match_result, review=None, fail_commit=False):
        self.match_result = match_result
        self.review = review
        self.added = []
        self.commit_count = 0
        self.refreshed = None
        self.fail_commit = fail_commit
        self.original_decision = (
            getattr(match_result, "decision", None)
            if match_result is not None
            else None
        )
        self.original_review_state = self._review_state(review)

    @staticmethod
    def _review_state(review):
        if review is None:
            return None
        return {
            field: getattr(review, field, None)
            for field in (
                "ai_decision",
                "human_decision",
                "correction",
                "final_decision",
                "reviewer",
                "reviewed_at",
            )
        }

    def query(self, model):
        if model is MatchResult:
            return FakeQuery(self.match_result)
        if model is ReviewRecord:
            return FakeQuery(self.review)
        raise AssertionError(f"Unexpected model: {model}")

    def add(self, review):
        self.added.append(review)
        self.review = review

    def commit(self):
        self.commit_count += 1
        if self.fail_commit:
            raise RuntimeError("Simulated persistence failure")

    def rollback(self):
        if self.match_result is not None:
            self.match_result.decision = self.original_decision
        if self.original_review_state is not None:
            for field, value in self.original_review_state.items():
                setattr(self.review, field, value)
        else:
            self.review = None
            self.added.clear()

    def refresh(self, review):
        if not getattr(review, "review_id", None):
            review.review_id = uuid4()
        self.refreshed = review


@pytest.mark.parametrize("decision", ["MATCH", "NO_MATCH"])
def test_review_request_accepts_established_decisions(decision):
    request = ReviewRequest(human_decision=decision)

    assert request.human_decision == decision
    assert request.match_result_id is None


def test_review_request_normalizes_decisions():
    assert ReviewRequest(human_decision=" match ").human_decision == "MATCH"


def test_review_request_rejects_invalid_decision():
    with pytest.raises(ValidationError):
        ReviewRequest(human_decision="REVIEW")


def test_mismatched_body_id_is_rejected_before_database_access():
    url_id = uuid4()
    request = ReviewRequest(
        match_result_id=uuid4(),
        human_decision="MATCH",
    )
    db = FakeSession(match_result=None)

    with pytest.raises(HTTPException) as exc_info:
        submit_review(url_id, request, db)

    assert exc_info.value.status_code == 422
    assert db.commit_count == 0


@pytest.mark.parametrize("decision", ["MATCH", "NO_MATCH"])
def test_review_updates_match_result_and_reuses_existing_review(
    decision,
    monkeypatch,
):
    monkeypatch.setattr(
        reviews_api,
        "apply_reviewed_identity_decision",
        lambda *_args: uuid4() if decision == "MATCH" else None,
    )
    monkeypatch.setattr(reviews_api, "record_audit_event", lambda **_kwargs: None)
    match_result_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="REVIEW",
        confidence=0.82,
        matched_fields=["first_name"],
        conflicting_fields=["phone"],
    )
    db = FakeSession(match_result=match_result)
    request = ReviewRequest(
        human_decision=decision,
        correction="Confirmed identity",
        reviewer="reviewer-1",
    )

    response = submit_review(
        match_result_id,
        request,
        db,
        current_user=SimpleNamespace(email="reviewer-1"),
    )
    first_review = db.review

    assert match_result.decision == decision
    assert match_result.confidence == 0.82
    assert match_result.matched_fields == ["first_name"]
    assert match_result.conflicting_fields == ["phone"]
    assert len(db.added) == 1
    assert first_review.match_result_id == match_result_id
    assert first_review.ai_decision == "REVIEW"
    assert first_review.human_decision == decision
    assert first_review.correction == "Confirmed identity"
    assert first_review.final_decision == decision
    assert first_review.reviewer == "reviewer-1"
    assert isinstance(first_review.reviewed_at, datetime)
    assert response.reviewed_at == first_review.reviewed_at
    assert db.commit_count == 1

    db.commit_count = 0
    db.added.clear()
    second_response = submit_review(
        match_result_id,
        ReviewRequest(human_decision=decision, reviewer="reviewer-2"),
        db,
        current_user=SimpleNamespace(email="reviewer-2"),
    )

    assert db.review is first_review
    assert db.added == []
    assert first_review.ai_decision == "REVIEW"
    assert first_review.human_decision == decision
    assert first_review.final_decision == decision
    assert first_review.reviewer == "reviewer-2"
    assert second_response.review_id == response.review_id
    assert db.commit_count == 1


def test_missing_match_result_returns_404():
    db = FakeSession(match_result=None)

    with pytest.raises(HTTPException) as exc_info:
        submit_review(uuid4(), ReviewRequest(human_decision="MATCH"), db)

    assert exc_info.value.status_code == 404
    assert db.commit_count == 0


def test_failed_persistence_rolls_back_review_and_match_result(monkeypatch):
    monkeypatch.setattr(
        reviews_api,
        "apply_reviewed_identity_decision",
        lambda *_args: uuid4(),
    )
    monkeypatch.setattr(reviews_api, "record_audit_event", lambda **_kwargs: None)
    match_result_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="REVIEW",
    )
    db = FakeSession(match_result=match_result, fail_commit=True)

    with pytest.raises(RuntimeError, match="Simulated persistence failure"):
        submit_review(
            match_result_id,
            ReviewRequest(human_decision="MATCH"),
            db,
            current_user=SimpleNamespace(email="reviewer@example.test"),
        )

    assert match_result.decision == "REVIEW"
    assert db.review is None
    assert db.added == []


@pytest.fixture
def queue_session():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE patient_sources (
                source_record_id CHAR(32) PRIMARY KEY,
                concord_patient_id CHAR(32) NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE match_results (
                match_result_id CHAR(32) PRIMARY KEY,
                source_a_record_id CHAR(32) NOT NULL,
                source_b_record_id CHAR(32) NOT NULL,
                decision VARCHAR(20) NOT NULL,
                confidence FLOAT NOT NULL,
                matched_fields JSON NOT NULL,
                conflicting_fields JSON NOT NULL,
                terminology_mappings JSON NOT NULL,
                reason TEXT,
                created_at DATETIME NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE review_records (
                review_id CHAR(32) PRIMARY KEY,
                match_result_id CHAR(32) NOT NULL,
                ai_decision VARCHAR(20) NOT NULL,
                human_decision VARCHAR(20),
                correction TEXT,
                final_decision VARCHAR(20),
                reviewer VARCHAR(100),
                reviewed_at DATETIME,
                created_at DATETIME NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE feedback_records (
                feedback_id CHAR(32) PRIMARY KEY,
                review_id CHAR(32) NOT NULL,
                feedback_type VARCHAR(30) NOT NULL,
                feedback_text TEXT,
                created_at DATETIME NOT NULL
            )
            """
        )
    with Session(engine) as session:
        yield session
    engine.dispose()


def insert_queue_match(
    session,
    *,
    decision="REVIEW",
    completed=False,
):
    match_result_id = uuid4()
    source_a_record_id = uuid4()
    source_b_record_id = uuid4()
    concord_patient_id_a = uuid4()
    concord_patient_id_b = uuid4()
    created_at = datetime(2026, 11, 8, 12, 0)

    session.execute(
        text(
            """
            INSERT INTO patient_sources (source_record_id, concord_patient_id)
            VALUES (:source_id, :patient_id)
            """
        ),
        [
            {
                "source_id": source_a_record_id.hex,
                "patient_id": concord_patient_id_a.hex,
            },
            {
                "source_id": source_b_record_id.hex,
                "patient_id": concord_patient_id_b.hex,
            },
        ],
    )
    session.execute(
        text(
            """
            INSERT INTO match_results (
                match_result_id, source_a_record_id, source_b_record_id,
                decision, confidence, matched_fields, conflicting_fields,
                terminology_mappings, reason, created_at
            ) VALUES (
                :match_id, :source_a, :source_b, :decision, :confidence,
                :matched, :conflicting, '[]', :reason, :created_at
            )
            """
        ),
        {
            "match_id": match_result_id.hex,
            "source_a": source_a_record_id.hex,
            "source_b": source_b_record_id.hex,
            "decision": decision,
            "confidence": 0.82,
            "matched": '["first_name", "date_of_birth"]',
            "conflicting": '["phone"]',
            "reason": "Two identity fields match",
            "created_at": created_at.isoformat(),
        },
    )
    if completed:
        session.execute(
            text(
                """
                INSERT INTO review_records (
                    review_id, match_result_id, ai_decision, human_decision,
                    final_decision, reviewed_at, created_at
                ) VALUES (
                    :review_id, :match_id, 'REVIEW', 'MATCH', 'MATCH',
                    :reviewed_at, :created_at
                )
                """
            ),
            {
                "review_id": uuid4().hex,
                "match_id": match_result_id.hex,
                "reviewed_at": created_at.isoformat(),
                "created_at": created_at.isoformat(),
            },
        )
    session.commit()
    return (
        match_result_id,
        concord_patient_id_a,
        concord_patient_id_b,
        created_at,
    )


def test_pending_review_queue_includes_evidence_and_excludes_completed(
    queue_session,
):
    pending = insert_queue_match(queue_session)
    completed = insert_queue_match(queue_session, completed=True)
    insert_queue_match(queue_session, decision="MATCH")

    result = get_pending_reviews(limit=25, offset=0, db=queue_session)

    assert result.limit == 25
    assert result.offset == 0
    assert len(result.items) == 1
    item = result.items[0]
    assert item.match_result_id == pending[0]
    assert item.concord_patient_id_a == pending[1]
    assert item.concord_patient_id_b == pending[2]
    assert item.ai_decision == "REVIEW"
    assert item.confidence == 0.82
    assert item.matched_fields == ["first_name", "date_of_birth"]
    assert item.conflicting_fields == ["phone"]
    assert item.reason == "Two identity fields match"
    assert item.created_at == pending[3]
    assert all(item.match_result_id != completed[0] for item in result.items)


def test_pending_review_queue_empty(queue_session):
    insert_queue_match(queue_session, decision="NO_MATCH")

    result = get_pending_reviews(limit=50, offset=0, db=queue_session)

    assert result.items == []
    assert result.limit == 50
    assert result.offset == 0


def test_feedback_type_must_not_be_blank():
    with pytest.raises(ValidationError):
        FeedbackRequest(feedback_type="  ")


def test_feedback_rejects_missing_review(queue_session):
    review_id = uuid4()

    with pytest.raises(HTTPException) as submit_error:
        submit_feedback(
            review_id,
            FeedbackRequest(feedback_type="correction"),
            queue_session,
        )

    with pytest.raises(HTTPException) as retrieve_error:
        get_review_feedback(review_id, queue_session)

    assert submit_error.value.status_code == 404
    assert retrieve_error.value.status_code == 404


def test_review_to_feedback_workflow(queue_session, monkeypatch):
    monkeypatch.setattr(
        reviews_api,
        "apply_reviewed_identity_decision",
        lambda *_args: uuid4(),
    )
    match_result_id, *_ = insert_queue_match(queue_session)

    pending = get_pending_reviews(limit=50, offset=0, db=queue_session)
    assert [item.match_result_id for item in pending.items] == [match_result_id]

    review = submit_review(
        match_result_id,
        ReviewRequest(human_decision="MATCH", reviewer="reviewer-1"),
        queue_session,
        current_user=SimpleNamespace(email="reviewer@example.test"),
    )
    assert review.ai_decision == "REVIEW"
    assert review.final_decision == "MATCH"

    pending_after_review = get_pending_reviews(
        limit=50,
        offset=0,
        db=queue_session,
    )
    assert pending_after_review.items == []

    feedback = submit_feedback(
        review.review_id,
        FeedbackRequest(
            feedback_type="decision_quality",
            feedback_text="The conflicting phone number was reviewed.",
        ),
        queue_session,
        current_user=SimpleNamespace(email="reviewer@example.test"),
    )
    retrieved = get_review_feedback(review.review_id, queue_session)

    assert feedback.review_id == review.review_id
    assert feedback.feedback_type == "decision_quality"
    assert len(retrieved.items) == 1
    assert retrieved.items[0].feedback_id == feedback.feedback_id
    assert retrieved.items[0].feedback_text == (
        "The conflicting phone number was reviewed."
    )



def test_ai_no_match_cannot_be_submitted_for_human_match(monkeypatch):
    merge_called = False

    def mock_merge(*_args):
        nonlocal merge_called
        merge_called = True
        return uuid4()

    monkeypatch.setattr(
        reviews_api,
        "apply_reviewed_identity_decision",
        mock_merge,
    )

    match_result_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="NO_MATCH",
    )
    db = FakeSession(match_result=match_result)

    with pytest.raises(HTTPException) as exc_info:
        submit_review(
            match_result_id,
            ReviewRequest(human_decision="MATCH"),
            db,
            current_user=SimpleNamespace(email="reviewer@example.test"),
        )

    assert exc_info.value.status_code == 409
    assert merge_called is False
    assert db.commit_count == 0


def test_existing_human_no_match_cannot_be_changed_to_match(monkeypatch):
    merge_called = False

    def mock_merge(*_args):
        nonlocal merge_called
        merge_called = True
        return uuid4()

    monkeypatch.setattr(
        reviews_api,
        "apply_reviewed_identity_decision",
        mock_merge,
    )

    match_result_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="NO_MATCH",
    )
    existing_review = SimpleNamespace(
        review_id=uuid4(),
        match_result_id=match_result_id,
        ai_decision="REVIEW",
        human_decision="NO_MATCH",
        correction="Identifiers conflict",
        final_decision="NO_MATCH",
        reviewer="reviewer1@example.test",
        reviewed_at=datetime.now(),
    )
    db = FakeSession(
        match_result=match_result,
        review=existing_review,
    )

    with pytest.raises(HTTPException) as exc_info:
        submit_review(
            match_result_id,
            ReviewRequest(human_decision="MATCH"),
            db,
            current_user=SimpleNamespace(email="reviewer2@example.test"),
        )

    assert exc_info.value.status_code == 409
    assert merge_called is False
    assert existing_review.human_decision == "NO_MATCH"
    assert match_result.decision == "NO_MATCH"
    assert db.commit_count == 0


def test_unique_match_result_id_constraint_in_database():
    """Verify that the database schema enforces UNIQUE on match_result_id in review_records."""
    from sqlalchemy import create_engine
    from sqlalchemy.exc import IntegrityError
    from app.core.base import Base
    from app.models.match_result import MatchResult
    from app.models.patient import ConcordPatient
    from app.models.patient_source import PatientSource
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.ext.compiler import compiles

    @compiles(JSONB, "sqlite")
    def compile_jsonb_sqlite(type_, compiler, **kw):
        return "JSON"

    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(
        engine,
        tables=[
            ConcordPatient.__table__,
            PatientSource.__table__,
            MatchResult.__table__,
            ReviewRecord.__table__,
        ],
    )

    with Session(engine) as session:
        match_id = uuid4()
        patient_a = ConcordPatient(first_name="A", last_name="B", gender="female")
        patient_b = ConcordPatient(first_name="C", last_name="D", gender="male")
        session.add_all([patient_a, patient_b])
        session.flush()

        source_a = PatientSource(
            concord_patient_id=patient_a.concord_patient_id,
            source_system="hospital_a",
            source_patient_id="PAT-A",
        )
        source_b = PatientSource(
            concord_patient_id=patient_b.concord_patient_id,
            source_system="hospital_b",
            source_patient_id="PAT-B",
        )
        session.add_all([source_a, source_b])
        session.flush()

        mr = MatchResult(
            match_result_id=match_id,
            source_a_record_id=source_a.source_record_id,
            source_b_record_id=source_b.source_record_id,
            decision="REVIEW",
            confidence=0.5,
            matched_fields=[],
            conflicting_fields=[],
            terminology_mappings=[],
        )
        session.add(mr)
        session.flush()

        # Insert first review record
        rev1 = ReviewRecord(
            review_id=uuid4(),
            match_result_id=match_id,
            ai_decision="REVIEW",
            human_decision="MATCH",
        )
        session.add(rev1)
        session.commit()

        # Attempt to insert a second review record for the same match_result_id
        rev2 = ReviewRecord(
            review_id=uuid4(),
            match_result_id=match_id,
            ai_decision="REVIEW",
            human_decision="NO_MATCH",
        )
        session.add(rev2)
        with pytest.raises(IntegrityError):
            session.commit()


def test_submit_review_integrity_error_rolls_back_and_returns_409(monkeypatch):
    """Verify that IntegrityError during review commit triggers rollback and returns HTTP 409."""
    from sqlalchemy.exc import IntegrityError

    match_result_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="REVIEW",
    )

    class IntegrityFailingSession(FakeSession):
        def commit(self):
            raise IntegrityError("duplicate key value violates unique constraint", params={}, orig=None)

    db = IntegrityFailingSession(match_result=match_result)

    with pytest.raises(HTTPException) as exc_info:
        submit_review(
            match_result_id,
            ReviewRequest(human_decision="NO_MATCH"),
            db,
            current_user=SimpleNamespace(email="reviewer@example.test"),
        )

    assert exc_info.value.status_code == 409
    assert "Another review submission for this match result has already been processed" in exc_info.value.detail
    assert match_result.decision == "REVIEW"  # rolled back to original


def test_submit_review_repeated_identical_match_is_idempotent_without_second_merge(monkeypatch):
    """Verify that repeating an identical completed MATCH decision does NOT invoke identity resolution again."""
    merge_call_count = 0

    def mock_merge(*_args):
        nonlocal merge_call_count
        merge_call_count += 1
        return uuid4()

    monkeypatch.setattr(
        reviews_api,
        "apply_reviewed_identity_decision",
        mock_merge,
    )

    match_result_id = uuid4()
    existing_patient_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="MATCH",
    )
    existing_review = SimpleNamespace(
        review_id=uuid4(),
        match_result_id=match_result_id,
        ai_decision="REVIEW",
        human_decision="MATCH",
        correction=None,
        final_decision="MATCH",
        reviewer="first_reviewer@example.test",
        reviewed_at=datetime.now(),
    )

    class SourceQuerySession(FakeSession):
        def query(self, model):
            if model is reviews_api.PatientSource:
                return FakeQuery(SimpleNamespace(concord_patient_id=existing_patient_id))
            return super().query(model)

    db = SourceQuerySession(
        match_result=match_result,
        review=existing_review,
    )

    response = submit_review(
        match_result_id,
        ReviewRequest(human_decision="MATCH"),
        db,
        current_user=SimpleNamespace(email="second_reviewer@example.test"),
    )

    # Merge must NOT be called again
    assert merge_call_count == 0
    assert response.human_decision == "MATCH"
    assert response.review_id == existing_review.review_id
    assert response.linked_concord_patient_id == existing_patient_id
    assert response.final_decision == "MATCH"


def test_submit_review_repeated_identical_no_match_is_idempotent():
    """Verify that repeating an identical completed NO_MATCH decision returns the existing review idempotently."""
    match_result_id = uuid4()
    match_result = SimpleNamespace(
        match_result_id=match_result_id,
        source_a_record_id=uuid4(),
        source_b_record_id=uuid4(),
        decision="NO_MATCH",
    )
    existing_review = SimpleNamespace(
        review_id=uuid4(),
        match_result_id=match_result_id,
        ai_decision="REVIEW",
        human_decision="NO_MATCH",
        correction="Confirmed different",
        final_decision="NO_MATCH",
        reviewer="first_reviewer@example.test",
        reviewed_at=datetime.now(),
    )

    db = FakeSession(
        match_result=match_result,
        review=existing_review,
    )

    response = submit_review(
        match_result_id,
        ReviewRequest(human_decision="NO_MATCH"),
        db,
        current_user=SimpleNamespace(email="second_reviewer@example.test"),
    )

    assert response.human_decision == "NO_MATCH"
    assert response.review_id == existing_review.review_id
    assert response.final_decision == "NO_MATCH"
    assert response.reviewer in ("first_reviewer@example.test", "second_reviewer@example.test")


