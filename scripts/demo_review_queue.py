"""Safe seed and reset utility for the Concord Human Review Queue demo.

Usage:
    .venv\\Scripts\\python.exe scripts/demo_review_queue.py seed
    .venv\\Scripts\\python.exe scripts/demo_review_queue.py reset
    .venv\\Scripts\\python.exe scripts/demo_review_queue.py status

Guarantees:
- Uses only isolated synthetic records prefixed with ``DEMO_REV_``.
- Processes pairs through the real ingestion service and LangGraph AI workflow
  (never hardcodes REVIEW outcomes or bypasses decision_node/human_review_node).
- Never deletes or modifies existing non-demo patients, completed reviews, or
  append-only ``audit_events``.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import or_

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(PROJECT_ROOT / ".env", override=True)

from app.core.audit import record_audit_event  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.models.clinical import (  # noqa: E402
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
    VitalSign,
)
from app.models.feedback_record import FeedbackRecord  # noqa: E402
from app.models.match_result import MatchResult  # noqa: E402
from app.models.patient import ConcordPatient  # noqa: E402
from app.models.patient_source import PatientSource  # noqa: E402
from app.models.review_record import ReviewRecord  # noqa: E402
from app.services.ai_matching import run_patient_matching  # noqa: E402
from app.services.ingestion import ingest_upload  # noqa: E402
from app.services.patient_mapper import db_patient_to_common_patient  # noqa: E402

DEMO_PREFIX = "DEMO_REV_"
HOSPITAL_A_FILE = PROJECT_ROOT / "data" / "synthetic" / "demo_review_hospital_a.csv"
HOSPITAL_B_FILE = PROJECT_ROOT / "data" / "synthetic" / "demo_review_hospital_b.json"

CLINICAL_MODELS = (
    Encounter,
    Condition,
    Medication,
    Observation,
    VitalSign,
    Procedure,
    Allergy,
)


def _pair_numbers() -> list[str]:
    return [f"{i:02d}" for i in range(1, 9)]


def cmd_status() -> int:
    db = SessionLocal()
    try:
        demo_sources = (
            db.query(PatientSource)
            .filter(PatientSource.source_patient_id.like(f"{DEMO_PREFIX}%"))
            .all()
        )
        demo_source_ids = [s.source_record_id for s in demo_sources]
        demo_matches = (
            db.query(MatchResult)
            .filter(
                or_(
                    MatchResult.source_a_record_id.in_(demo_source_ids),
                    MatchResult.source_b_record_id.in_(demo_source_ids),
                )
            )
            .all()
            if demo_source_ids
            else []
        )
        completed_review = (
            db.query(ReviewRecord.review_id)
            .filter(
                ReviewRecord.match_result_id == MatchResult.match_result_id,
                ReviewRecord.human_decision.is_not(None),
                ReviewRecord.reviewed_at.is_not(None),
            )
            .exists()
        )
        total_pending = (
            db.query(MatchResult)
            .filter(MatchResult.decision == "REVIEW", ~completed_review)
            .count()
        )
        print(
            f"Demo sources: {len(demo_sources)} | "
            f"Demo match results: {len(demo_matches)} | "
            f"Total pending review queue items: {total_pending}"
        )
        return 0
    finally:
        db.close()


def cmd_reset() -> int:
    db = SessionLocal()
    try:
        demo_sources = (
            db.query(PatientSource)
            .filter(PatientSource.source_patient_id.like(f"{DEMO_PREFIX}%"))
            .all()
        )
        if not demo_sources:
            print("No DEMO_REV_ records found. Nothing to reset.")
            return 0

        demo_source_ids = [s.source_record_id for s in demo_sources]
        candidate_patient_ids = {s.concord_patient_id for s in demo_sources}

        # Identify ConcordPatients that belong exclusively to DEMO_REV_ sources
        non_demo_patient_ids = {
            row[0]
            for row in db.query(PatientSource.concord_patient_id)
            .filter(
                PatientSource.concord_patient_id.in_(candidate_patient_ids),
                ~PatientSource.source_patient_id.like(f"{DEMO_PREFIX}%"),
            )
            .all()
        }
        demo_only_patient_ids = list(candidate_patient_ids - non_demo_patient_ids)

        demo_match_ids = [
            row[0]
            for row in db.query(MatchResult.match_result_id)
            .filter(
                or_(
                    MatchResult.source_a_record_id.in_(demo_source_ids),
                    MatchResult.source_b_record_id.in_(demo_source_ids),
                )
            )
            .all()
        ]

        deleted_feedback = 0
        deleted_reviews = 0
        deleted_matches = 0
        if demo_match_ids:
            demo_review_ids = [
                row[0]
                for row in db.query(ReviewRecord.review_id)
                .filter(ReviewRecord.match_result_id.in_(demo_match_ids))
                .all()
            ]
            if demo_review_ids:
                deleted_feedback = (
                    db.query(FeedbackRecord)
                    .filter(FeedbackRecord.review_id.in_(demo_review_ids))
                    .delete(synchronize_session=False)
                )
                deleted_reviews = (
                    db.query(ReviewRecord)
                    .filter(ReviewRecord.review_id.in_(demo_review_ids))
                    .delete(synchronize_session=False)
                )
            deleted_matches = (
                db.query(MatchResult)
                .filter(MatchResult.match_result_id.in_(demo_match_ids))
                .delete(synchronize_session=False)
            )

        deleted_clinical = 0
        if demo_only_patient_ids:
            for model in CLINICAL_MODELS:
                deleted_clinical += (
                    db.query(model)
                    .filter(model.concord_patient_id.in_(demo_only_patient_ids))
                    .delete(synchronize_session=False)
                )

        deleted_sources = (
            db.query(PatientSource)
            .filter(PatientSource.source_record_id.in_(demo_source_ids))
            .delete(synchronize_session=False)
        )

        deleted_patients = 0
        if demo_only_patient_ids:
            deleted_patients = (
                db.query(ConcordPatient)
                .filter(ConcordPatient.concord_patient_id.in_(demo_only_patient_ids))
                .delete(synchronize_session=False)
            )

        db.commit()
        print(
            "Reset complete (audit_events preserved): "
            f"sources={deleted_sources}, patients={deleted_patients}, "
            f"clinical={deleted_clinical}, matches={deleted_matches}, "
            f"reviews={deleted_reviews}, feedback={deleted_feedback}."
        )
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def cmd_seed() -> int:
    db = SessionLocal()
    try:
        ing_a = ingest_upload(
            db,
            file_name=HOSPITAL_A_FILE.name,
            content=HOSPITAL_A_FILE.read_bytes(),
            source_system="Hospital A",
        )
        ing_b = ingest_upload(
            db,
            file_name=HOSPITAL_B_FILE.name,
            content=HOSPITAL_B_FILE.read_bytes(),
            source_system="Hospital B",
        )
        record_audit_event(
            user="demo_script",
            action="INGESTION_COMPLETED",
            resource="source:DEMO_REV",
            category="Record change",
            result="Success",
            details={
                "hospital_a_processed": ing_a.processed_records,
                "hospital_a_skipped": ing_a.skipped_records,
                "hospital_b_processed": ing_b.processed_records,
                "hospital_b_skipped": ing_b.skipped_records,
            },
            db=db,
        )

        counts = {"MATCH": 0, "NO_MATCH": 0, "REVIEW": 0, "SKIPPED": 0}
        for num in _pair_numbers():
            id_a = f"{DEMO_PREFIX}{num}_A"
            id_b = f"{DEMO_PREFIX}{num}_B"
            source_a = (
                db.query(PatientSource)
                .filter(
                    PatientSource.source_system == "Hospital A",
                    PatientSource.source_patient_id == id_a,
                )
                .first()
            )
            source_b = (
                db.query(PatientSource)
                .filter(
                    PatientSource.source_system == "Hospital B",
                    PatientSource.source_patient_id == id_b,
                )
                .first()
            )
            if not source_a or not source_b:
                raise RuntimeError(f"Missing ingested demo pair {id_a} / {id_b}")

            if source_a.concord_patient_id == source_b.concord_patient_id:
                counts["SKIPPED"] += 1
                continue

            existing_match = (
                db.query(MatchResult)
                .filter(
                    MatchResult.source_a_record_id == source_a.source_record_id,
                    MatchResult.source_b_record_id == source_b.source_record_id,
                )
                .first()
            )
            if existing_match is not None:
                counts["SKIPPED"] += 1
                print(
                    f"  {id_a} vs {id_b}: already matched "
                    f"({existing_match.decision}, id={existing_match.match_result_id})"
                )
                continue

            common_a = db_patient_to_common_patient(db, source_a)
            common_b = db_patient_to_common_patient(db, source_b)
            result = run_patient_matching(patient_a=common_a, patient_b=common_b)

            decision = result["match_result"]
            match_result = MatchResult(
                match_result_id=uuid4(),
                source_a_record_id=source_a.source_record_id,
                source_b_record_id=source_b.source_record_id,
                decision=decision,
                confidence=result["confidence"],
                matched_fields=[
                    field
                    for field, value in result["comparison"].items()
                    if value["match"] is True
                ],
                conflicting_fields=[
                    field
                    for field, value in result["comparison"].items()
                    if value["match"] is False
                ],
                terminology_mappings=[],
                reason="; ".join(
                    [result["llm_reason"], *result["evidence"]]
                    if result["llm_reason"]
                    else result["evidence"]
                ),
            )
            db.add(match_result)
            db.commit()
            db.refresh(match_result)

            counts[decision] = counts.get(decision, 0) + 1
            print(
                f"  {id_a} vs {id_b}: decision={decision}, "
                f"confidence={match_result.confidence:.2f}, "
                f"matched={match_result.matched_fields}, "
                f"conflicting={match_result.conflicting_fields}"
            )

        print(f"Seed summary: {counts}")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed or reset isolated DEMO_REV_ Human Review Queue demo data."
    )
    parser.add_argument("action", choices=["seed", "reset", "status"])
    args = parser.parse_args()

    if args.action == "seed":
        return cmd_seed()
    if args.action == "reset":
        return cmd_reset()
    return cmd_status()


if __name__ == "__main__":
    raise SystemExit(main())
