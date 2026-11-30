"""Real PostgreSQL concurrency, rollback, idempotency, and conflict tests for Human Review."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date
import threading
from uuid import uuid4

from dotenv import dotenv_values
from fastapi import HTTPException
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.v1.reviews import submit_review
from app.models.match_result import MatchResult
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.review_record import ReviewRecord
from app.models.user import User
from app.schemas.review import ReviewRequest

_PG_URL = dotenv_values(".env").get("DATABASE_URL") or ""
if not _PG_URL.startswith("postgresql"):
    raise RuntimeError("PostgreSQL DATABASE_URL in .env is required for pg_integration tests")

_pg_engine = create_engine(_PG_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_pg_engine)


def _make_user(email: str = "pg-concurrency-reviewer@concord.local") -> User:
    return User(
        id=str(uuid4()),
        email=email,
        hashed_password="not-used-in-direct-call",
        is_active=True,
        is_admin=False,
    )


def _seed_review_pair(db, prefix: str):
    patient_a = ConcordPatient(
        concord_patient_id=uuid4(),
        first_name=f"{prefix}Alice",
        last_name="ConcordTest",
        date_of_birth=date(1990, 1, 15),
        gender="female",
    )
    patient_b = ConcordPatient(
        concord_patient_id=uuid4(),
        first_name=f"{prefix}Alice",
        last_name="ConcordTest",
        date_of_birth=date(1990, 1, 15),
        gender="female",
    )
    db.add_all([patient_a, patient_b])
    db.flush()

    source_a = PatientSource(
        source_record_id=uuid4(),
        concord_patient_id=patient_a.concord_patient_id,
        source_system="Hospital A",
        source_patient_id=f"{prefix}-A-{uuid4().hex[:8]}",
    )
    source_b = PatientSource(
        source_record_id=uuid4(),
        concord_patient_id=patient_b.concord_patient_id,
        source_system="Hospital B",
        source_patient_id=f"{prefix}-B-{uuid4().hex[:8]}",
    )
    db.add_all([source_a, source_b])
    db.flush()

    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=source_a.source_record_id,
        source_b_record_id=source_b.source_record_id,
        decision="REVIEW",
        confidence=0.78,
        matched_fields=["first_name", "last_name", "date_of_birth"],
        conflicting_fields=["address"],
        terminology_mappings=[],
        reason="PG concurrency integration test fixture",
    )
    db.add(match_result)
    db.commit()
    return patient_a.concord_patient_id, patient_b.concord_patient_id, source_a.source_record_id, source_b.source_record_id, match_result.match_result_id


def _cleanup_test_entities(patient_ids, source_ids, match_ids):
    db = SessionLocal()
    try:
        if match_ids:
            db.query(ReviewRecord).filter(ReviewRecord.match_result_id.in_(match_ids)).delete(synchronize_session=False)
            db.query(MatchResult).filter(MatchResult.match_result_id.in_(match_ids)).delete(synchronize_session=False)
        if source_ids:
            db.query(PatientSource).filter(PatientSource.source_record_id.in_(source_ids)).delete(synchronize_session=False)
        if patient_ids:
            db.query(ConcordPatient).filter(ConcordPatient.concord_patient_id.in_(patient_ids)).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


@pytest.mark.pg_integration
def test_pg_concurrent_identical_match_submissions_serialize_and_remain_unique():
    db = SessionLocal()
    patient_ids, source_ids, match_ids = [], [], []
    try:
        pa_id, pb_id, sa_id, sb_id, mr_id = _seed_review_pair(db, "pgsame")
        patient_ids.extend([pa_id, pb_id])
        source_ids.extend([sa_id, sb_id])
        match_ids.append(mr_id)
    finally:
        db.close()

    try:
        barrier = threading.Barrier(2)

        def worker(email: str):
            session = SessionLocal()
            try:
                barrier.wait(timeout=10)
                return submit_review(
                    match_result_id=mr_id,
                    request=ReviewRequest(human_decision="MATCH", correction="Concurrent same decision"),
                    db=session,
                    current_user=_make_user(email),
                )
            finally:
                session.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(worker, "reviewer1@concord.local")
            f2 = pool.submit(worker, "reviewer2@concord.local")
            r1 = f1.result(timeout=15)
            r2 = f2.result(timeout=15)

        assert r1.review_id == r2.review_id
        assert r1.human_decision == "MATCH"
        assert r2.human_decision == "MATCH"

        verify = SessionLocal()
        try:
            reviews = verify.query(ReviewRecord).filter(ReviewRecord.match_result_id == mr_id).all()
            assert len(reviews) == 1
            assert reviews[0].ai_decision == "REVIEW"
            assert reviews[0].human_decision == "MATCH"
            mr = verify.query(MatchResult).filter(MatchResult.match_result_id == mr_id).one()
            assert mr.decision == "MATCH"
            src_a = verify.query(PatientSource).filter(PatientSource.source_record_id == sa_id).one()
            src_b = verify.query(PatientSource).filter(PatientSource.source_record_id == sb_id).one()
            assert src_a.concord_patient_id == src_b.concord_patient_id
        finally:
            verify.close()
    finally:
        _cleanup_test_entities(patient_ids, source_ids, match_ids)


@pytest.mark.pg_integration
def test_pg_concurrent_conflicting_decisions_return_409_and_preserve_winner():
    db = SessionLocal()
    patient_ids, source_ids, match_ids = [], [], []
    try:
        pa_id, pb_id, sa_id, sb_id, mr_id = _seed_review_pair(db, "pgconflict")
        patient_ids.extend([pa_id, pb_id])
        source_ids.extend([sa_id, sb_id])
        match_ids.append(mr_id)
    finally:
        db.close()

    try:
        barrier = threading.Barrier(2)

        def worker(decision: str):
            session = SessionLocal()
            try:
                barrier.wait(timeout=10)
                return submit_review(
                    match_result_id=mr_id,
                    request=ReviewRequest(human_decision=decision),
                    db=session,
                    current_user=_make_user(f"{decision.lower()}@concord.local"),
                )
            finally:
                session.close()

        outcomes = []
        errors = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(worker, "MATCH"), pool.submit(worker, "NO_MATCH")]
            for f in futures:
                try:
                    outcomes.append(f.result(timeout=15))
                except HTTPException as exc:
                    errors.append(exc)

        assert len(outcomes) == 1
        assert len(errors) == 1
        assert errors[0].status_code == 409

        verify = SessionLocal()
        try:
            reviews = verify.query(ReviewRecord).filter(ReviewRecord.match_result_id == mr_id).all()
            assert len(reviews) == 1
            assert reviews[0].human_decision == outcomes[0].human_decision
            assert reviews[0].ai_decision == "REVIEW"
        finally:
            verify.close()
    finally:
        _cleanup_test_entities(patient_ids, source_ids, match_ids)


@pytest.mark.pg_integration
def test_pg_overlapping_patient_identity_reviews_concurrently():
    db = SessionLocal()
    patient_ids, source_ids, match_ids = [], [], []
    try:
        p1 = ConcordPatient(concord_patient_id=uuid4(), first_name="Overlap", last_name="One", date_of_birth=date(1985, 5, 5), gender="male")
        p2 = ConcordPatient(concord_patient_id=uuid4(), first_name="Overlap", last_name="Two", date_of_birth=date(1985, 5, 5), gender="male")
        p3 = ConcordPatient(concord_patient_id=uuid4(), first_name="Overlap", last_name="Three", date_of_birth=date(1985, 5, 5), gender="male")
        db.add_all([p1, p2, p3])
        db.flush()
        patient_ids.extend([p1.concord_patient_id, p2.concord_patient_id, p3.concord_patient_id])

        s1 = PatientSource(source_record_id=uuid4(), concord_patient_id=p1.concord_patient_id, source_system="Hospital A", source_patient_id=f"OV-A-{uuid4().hex[:8]}")
        s2 = PatientSource(source_record_id=uuid4(), concord_patient_id=p2.concord_patient_id, source_system="Hospital B", source_patient_id=f"OV-B-{uuid4().hex[:8]}")
        s3 = PatientSource(source_record_id=uuid4(), concord_patient_id=p3.concord_patient_id, source_system="Hospital C", source_patient_id=f"OV-C-{uuid4().hex[:8]}")
        db.add_all([s1, s2, s3])
        db.flush()
        source_ids.extend([s1.source_record_id, s2.source_record_id, s3.source_record_id])

        mr1 = MatchResult(match_result_id=uuid4(), source_a_record_id=s1.source_record_id, source_b_record_id=s2.source_record_id, decision="REVIEW", confidence=0.80, matched_fields=["last_name"], conflicting_fields=["first_name"], terminology_mappings=[])
        mr2 = MatchResult(match_result_id=uuid4(), source_a_record_id=s1.source_record_id, source_b_record_id=s3.source_record_id, decision="REVIEW", confidence=0.79, matched_fields=["last_name"], conflicting_fields=["first_name"], terminology_mappings=[])
        db.add_all([mr1, mr2])
        db.commit()
        match_ids.extend([mr1.match_result_id, mr2.match_result_id])
    finally:
        db.close()

    try:
        barrier = threading.Barrier(2)

        def worker(mr_id):
            session = SessionLocal()
            try:
                barrier.wait(timeout=10)
                return submit_review(
                    match_result_id=mr_id,
                    request=ReviewRequest(human_decision="MATCH"),
                    db=session,
                    current_user=_make_user(),
                )
            finally:
                session.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(worker, mr1.match_result_id)
            f2 = pool.submit(worker, mr2.match_result_id)
            res1 = f1.result(timeout=15)
            res2 = f2.result(timeout=15)

        assert res1.human_decision == "MATCH"
        assert res2.human_decision == "MATCH"

        verify = SessionLocal()
        try:
            reviews = verify.query(ReviewRecord).filter(ReviewRecord.match_result_id.in_(match_ids)).all()
            assert len(reviews) == 2
            srcs = verify.query(PatientSource).filter(PatientSource.source_record_id.in_(source_ids)).all()
            assert len({s.concord_patient_id for s in srcs}) == 1
        finally:
            verify.close()
    finally:
        _cleanup_test_entities(patient_ids, source_ids, match_ids)


@pytest.mark.pg_integration
def test_pg_mid_transaction_rollback_leaves_no_partial_state(monkeypatch):
    db = SessionLocal()
    patient_ids, source_ids, match_ids = [], [], []
    try:
        pa_id, pb_id, sa_id, sb_id, mr_id = _seed_review_pair(db, "pgrollback")
        patient_ids.extend([pa_id, pb_id])
        source_ids.extend([sa_id, sb_id])
        match_ids.append(mr_id)
    finally:
        db.close()

    try:
        session = SessionLocal()
        original_commit = session.commit

        def fail_commit():
            raise RuntimeError("Simulated PostgreSQL commit failure")

        monkeypatch.setattr(session, "commit", fail_commit)
        try:
            with pytest.raises(RuntimeError, match="Simulated PostgreSQL commit failure"):
                submit_review(
                    match_result_id=mr_id,
                    request=ReviewRequest(human_decision="MATCH"),
                    db=session,
                    current_user=_make_user(),
                )
        finally:
            monkeypatch.setattr(session, "commit", original_commit)
            session.close()

        verify = SessionLocal()
        try:
            reviews = verify.query(ReviewRecord).filter(ReviewRecord.match_result_id == mr_id).all()
            assert len(reviews) == 0
            mr = verify.query(MatchResult).filter(MatchResult.match_result_id == mr_id).one()
            assert mr.decision == "REVIEW"
            src_a = verify.query(PatientSource).filter(PatientSource.source_record_id == sa_id).one()
            src_b = verify.query(PatientSource).filter(PatientSource.source_record_id == sb_id).one()
            assert src_a.concord_patient_id == pa_id
            assert src_b.concord_patient_id == pb_id
        finally:
            verify.close()
    finally:
        _cleanup_test_entities(patient_ids, source_ids, match_ids)


@pytest.mark.pg_integration
def test_pg_repeated_identical_decisions_are_idempotent_without_second_merge(monkeypatch):
    import app.api.v1.reviews as reviews_module

    db = SessionLocal()
    patient_ids, source_ids, match_ids = [], [], []
    try:
        pa_id, pb_id, sa_id, sb_id, mr_id = _seed_review_pair(db, "pgidem")
        patient_ids.extend([pa_id, pb_id])
        source_ids.extend([sa_id, sb_id])
        match_ids.append(mr_id)
    finally:
        db.close()

    try:
        merge_calls = []
        original_merge = reviews_module.apply_reviewed_identity_decision

        def spy_merge(*args, **kwargs):
            merge_calls.append(args)
            return original_merge(*args, **kwargs)

        monkeypatch.setattr(reviews_module, "apply_reviewed_identity_decision", spy_merge)

        s1 = SessionLocal()
        try:
            r1 = submit_review(
                match_result_id=mr_id,
                request=ReviewRequest(human_decision="MATCH", correction="First"),
                db=s1,
                current_user=_make_user(),
            )
        finally:
            s1.close()

        s2 = SessionLocal()
        try:
            r2 = submit_review(
                match_result_id=mr_id,
                request=ReviewRequest(human_decision="MATCH", correction="Second"),
                db=s2,
                current_user=_make_user(),
            )
        finally:
            s2.close()

        assert r1.review_id == r2.review_id
        assert len(merge_calls) == 1
        assert r2.linked_concord_patient_id is not None

        with pytest.raises(HTTPException) as exc_info:
            s3 = SessionLocal()
            try:
                submit_review(
                    match_result_id=mr_id,
                    request=ReviewRequest(human_decision="NO_MATCH"),
                    db=s3,
                    current_user=_make_user(),
                )
            finally:
                s3.close()
        assert exc_info.value.status_code == 409
    finally:
        _cleanup_test_entities(patient_ids, source_ids, match_ids)
