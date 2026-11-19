from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.match_result import MatchResult
from backend.app.models.patient import ConcordPatient
from backend.app.models.patient_source import PatientSource
from backend.app.schemas.matching import (
    MatchingRequest,
    MatchingResponse,
)
from backend.app.services.ai_matching import run_patient_matching
from backend.app.services.patient_mapper import source_patient_to_common_patient

router = APIRouter(
    prefix="/matching",
    tags=["Matching"],
)


@router.post("/run", response_model=MatchingResponse)
def run_matching(
    request: MatchingRequest,
    db: Session = Depends(get_db),
):
    # Find source patient records
    patient_a = (
        db.query(PatientSource)
        .filter(PatientSource.source_record_id == request.patient_a_id)
        .first()
    )

    patient_b = (
        db.query(PatientSource)
        .filter(PatientSource.source_record_id == request.patient_b_id)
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

    concord_patient_a = db.get(
        ConcordPatient,
        patient_a.concord_patient_id,
    )
    concord_patient_b = db.get(
        ConcordPatient,
        patient_b.concord_patient_id,
    )
    if concord_patient_a is None or concord_patient_b is None:
        raise HTTPException(
            status_code=409,
            detail="A source record is missing its Concord patient",
        )

    # Run Concord AI matching workflow
    result = run_patient_matching(
        patient_a=source_patient_to_common_patient(
            patient_a,
            concord_patient_a,
        ),
        patient_b=source_patient_to_common_patient(
            patient_b,
            concord_patient_b,
        ),
    )

    # Save AI matching result
    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=request.patient_a_id,
        source_b_record_id=request.patient_b_id,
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
        reason="; ".join(result["evidence"]),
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

@router.post("/test-result", response_model=MatchingResponse)
def create_test_match_result(
    request: MatchingRequest,
    db: Session = Depends(get_db),
):
    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=request.patient_a_id,
        source_b_record_id=request.patient_b_id,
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