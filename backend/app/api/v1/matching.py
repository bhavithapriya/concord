
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.services.patient_mapper import db_patient_to_common_patient
from app.models.match_result import MatchResult
from app.models.patient_source import PatientSource
from app.schemas.matching import (
    MatchingRequest,
    MatchingResponse,
)
from app.services.ai_matching import run_patient_matching


router = APIRouter(
    prefix="/matching",
    tags=["Matching"],
    dependencies=[Depends(require_roles("Administrator", "Clinical Reviewer", "Interoperability Operator"))],
)


@router.post("/run", response_model=MatchingResponse)
def run_matching(
    request: MatchingRequest,
    db: Session = Depends(get_db),
):
    # Find source patient records by source_record_id or concord_patient_id
    patient_a = (
        db.query(PatientSource)
        .filter(
            (PatientSource.source_record_id == request.patient_a_id)
            | (PatientSource.concord_patient_id == request.patient_a_id)
        )
        .first()
    )

    patient_b = (
        db.query(PatientSource)
        .filter(
            (PatientSource.source_record_id == request.patient_b_id)
            | (PatientSource.concord_patient_id == request.patient_b_id)
        )
        .first()
    )

    if not patient_a:
        raise HTTPException(
            status_code=404,
            detail="Patient A source record not found",
        )

    if not patient_b:
        raise HTTPException(
            status_code=404,
            detail="Patient B source record not found",
        )

    if patient_a.source_system == patient_b.source_system:
        raise HTTPException(
            status_code=422,
            detail="Matching requires records from different source systems",
        )

    if patient_a.concord_patient_id == patient_b.concord_patient_id:
        raise HTTPException(
            status_code=409,
            detail="The source records are already linked to one Concord patient",
        )

    # Convert database records into CommonPatient objects
    try:
        common_patient_a = db_patient_to_common_patient(db, patient_a)
        common_patient_b = db_patient_to_common_patient(db, patient_b)

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    # Run Concord AI matching workflow
    try:
        result = run_patient_matching(
            patient_a=common_patient_a,
            patient_b=common_patient_b,
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail="AI service unavailable",
        ) from exc

    # Save AI matching result
    match_result = MatchResult(
        match_result_id=uuid4(),

        # Always store actual PatientSource foreign keys
        source_a_record_id=patient_a.source_record_id,
        source_b_record_id=patient_b.source_record_id,

        decision=result["match_result"],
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

    try:
        db.add(match_result)
        db.commit()
        db.refresh(match_result)

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save matching result",
        ) from exc

    return MatchingResponse(
        match_result_id=match_result.match_result_id,
        patient_a_id=request.patient_a_id,
        patient_b_id=request.patient_b_id,
        decision=match_result.decision,
        confidence=match_result.confidence,
        matched_fields=match_result.matched_fields,
        conflicting_fields=match_result.conflicting_fields,
        terminology_mappings=match_result.terminology_mappings,
        reason=match_result.reason,
    )


@router.post(
    "/test-result",
    response_model=MatchingResponse,
    dependencies=[Depends(require_roles("Administrator"))],
)
def create_test_match_result(
    request: MatchingRequest,
    db: Session = Depends(get_db),
):
    source_a_records = (
        db.query(PatientSource)
        .filter(
            PatientSource.concord_patient_id == request.patient_a_id
        )
        .all()
    )

    source_b_records = (
        db.query(PatientSource)
        .filter(
            PatientSource.concord_patient_id == request.patient_b_id
        )
        .all()
    )

    if not source_a_records or not source_b_records:
        raise HTTPException(
            status_code=400,
            detail=(
                "Source identity records must be created through ingestion "
                "for both Concord patients"
            ),
        )

    if len(source_a_records) > 1 or len(source_b_records) > 1:
        raise HTTPException(
            status_code=409,
            detail=(
                "Ambiguous source identity: each Concord patient must have "
                "exactly one PatientSource record"
            ),
        )

    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=source_a_records[0].source_record_id,
        source_b_record_id=source_b_records[0].source_record_id,
        decision="REVIEW",
        confidence=0.75,
        matched_fields=[
            "first_name",
            "last_name",
            "date_of_birth",
            "gender",
            "phone",
        ],
        conflicting_fields=[
            "address",
        ],
        terminology_mappings=[],
        reason="Test match result created for Human Review workflow.",
    )

    db.add(match_result)
    db.commit()
    db.refresh(match_result)

    return MatchingResponse(
        match_result_id=match_result.match_result_id,
        patient_a_id=request.patient_a_id,
        patient_b_id=request.patient_b_id,
        decision=match_result.decision,
        confidence=match_result.confidence,
        matched_fields=match_result.matched_fields,
        conflicting_fields=match_result.conflicting_fields,
        terminology_mappings=match_result.terminology_mappings,
        reason=match_result.reason,
    )
