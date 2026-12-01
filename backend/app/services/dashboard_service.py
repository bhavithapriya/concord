from concurrent.futures import ThreadPoolExecutor, as_completed

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.match_result import MatchResult
from app.models.review_record import ReviewRecord
from app.models.feedback_record import FeedbackRecord

from app.models.clinical import (
    Encounter,
    Condition,
    Medication,
    Observation,
    Procedure,
    Allergy,
)

from fhir.hapi_client import get_resource_count


from datetime import date, datetime, time, timezone

def get_dashboard_summary(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:

    # =====================================================
    # 1. PATIENT STATISTICS
    # =====================================================

    total_patients = (
        db.query(
            func.count(ConcordPatient.concord_patient_id)
        ).scalar()
        or 0
    )

    # =====================================================
    # 2. HOSPITAL SOURCE STATISTICS
    # =====================================================

    total_sources = (
        db.query(
            func.count(PatientSource.source_record_id)
        ).scalar()
        or 0
    )

    hospital_rows = (
        db.query(
            PatientSource.source_system,
            func.count(PatientSource.source_record_id),
        )
        .group_by(PatientSource.source_system)
        .all()
    )

    hospital_distribution = {
        hospital: count
        for hospital, count in hospital_rows
    }

    # =====================================================
    # 3. MATCHING STATISTICS
    # =====================================================

    total_matches = (
        db.query(
            func.count(MatchResult.match_result_id)
        ).scalar()
        or 0
    )

    match_rows = (
        db.query(
            MatchResult.decision,
            func.count(MatchResult.match_result_id),
        )
        .group_by(MatchResult.decision)
        .all()
    )

    match_distribution = {
        decision: count
        for decision, count in match_rows
    }

    # =====================================================
    # 4. PENDING REVIEW STATISTICS
    # =====================================================

    completed_review_exists = (
        db.query(ReviewRecord.review_id)
        .filter(
            ReviewRecord.match_result_id
            == MatchResult.match_result_id,
            ReviewRecord.human_decision.is_not(None),
            ReviewRecord.reviewed_at.is_not(None),
        )
        .exists()
    )

    pending_reviews = (
        db.query(
            func.count(MatchResult.match_result_id)
        )
        .filter(
            MatchResult.decision == "REVIEW",
            ~completed_review_exists,
        )
        .scalar()
        or 0
    )

    # =====================================================
    # 5. HUMAN REVIEW STATISTICS
    # =====================================================

    completed_reviews = (
        db.query(
            func.count(ReviewRecord.review_id)
        )
        .filter(
            ReviewRecord.human_decision.is_not(None),
            ReviewRecord.reviewed_at.is_not(None),
        )
        .scalar()
        or 0
    )

    human_match = (
        db.query(
            func.count(ReviewRecord.review_id)
        )
        .filter(
            ReviewRecord.human_decision == "MATCH",
            ReviewRecord.reviewed_at.is_not(None),
        )
        .scalar()
        or 0
    )

    human_no_match = (
        db.query(
            func.count(ReviewRecord.review_id)
        )
        .filter(
            ReviewRecord.human_decision == "NO_MATCH",
            ReviewRecord.reviewed_at.is_not(None),
        )
        .scalar()
        or 0
    )

    # =====================================================
    # 6. FEEDBACK STATISTICS
    # =====================================================

    total_feedback = (
        db.query(
            func.count(FeedbackRecord.feedback_id)
        ).scalar()
        or 0
    )

    # =====================================================
    # 7. POSTGRESQL CLINICAL RECORD STATISTICS
    # =====================================================

    clinical_records = {
        "encounters": db.query(
            func.count(Encounter.encounter_id)
        ).scalar() or 0,

        "conditions": db.query(
            func.count(Condition.condition_id)
        ).scalar() or 0,

        "medications": db.query(
            func.count(Medication.medication_id)
        ).scalar() or 0,

        "observations": db.query(
            func.count(Observation.observation_id)
        ).scalar() or 0,

        "procedures": db.query(
            func.count(Procedure.procedure_id)
        ).scalar() or 0,

        "allergies": db.query(
            func.count(Allergy.allergy_id)
        ).scalar() or 0,
    }

    total_clinical_records = sum(
        clinical_records.values()
    )

    # =====================================================
    # 8. HAPI FHIR RESOURCE STATISTICS
    # =====================================================

    fhir_resource_types = [
        "Patient",
        "Encounter",
        "Condition",
        "Observation",
        "Medication",
        "Procedure",
        "AllergyIntolerance",
    ]

    fhir_counts = {}
    fhir_errors = {}

    # Query HAPI FHIR resource counts concurrently.
    # Each request has its own timeout in hapi_client.py.

    with ThreadPoolExecutor(max_workers=7) as executor:

        futures = {
            executor.submit(
                get_resource_count,
                resource_type
            ): resource_type

            for resource_type in fhir_resource_types
        }

        for future in as_completed(futures):

            resource_type = futures[future]

            try:
                fhir_counts[resource_type] = future.result()

            except Exception as exc:

                fhir_counts[resource_type] = None

                fhir_errors[resource_type] = str(exc)

    # Calculate total successful FHIR resource counts.

    successful_counts = [
        count
        for count in fhir_counts.values()
        if count is not None
    ]

    fhir_total = sum(successful_counts)

    # Determine HAPI FHIR connection status.

    if not fhir_errors:
        fhir_status = "connected"

    elif successful_counts:
        fhir_status = "partial"

    else:
        fhir_status = "unavailable"

    # =====================================================
    # 9. RETURN COMPLETE DASHBOARD SUMMARY
    # =====================================================

    return {

        "patients": {
            "total": total_patients,
        },

        "sources": {
            "total": total_sources,
            "by_hospital": hospital_distribution,
        },

        "matching": {
            "total": total_matches,
            "by_decision": match_distribution,
        },

        "reviews": {
            "pending": pending_reviews,
            "completed": completed_reviews,
            "human_match": human_match,
            "human_no_match": human_no_match,
        },

        "feedback": {
            "total": total_feedback,
        },

        "clinical_records": {
            **clinical_records,
            "total": total_clinical_records,
        },

        "fhir": {
            "server": "HAPI FHIR R4",
            "status": fhir_status,
            "total_resources": fhir_total,
            "resource_counts": fhir_counts,
            "errors": fhir_errors,
        },
    }