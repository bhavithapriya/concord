from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.match_result import MatchResult
from backend.app.models.review_record import ReviewRecord
from backend.app.schemas.review import ReviewRequest, ReviewResponse
from backend.app.services.identity_resolution import (
    apply_reviewed_identity_decision,
)


router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
)


@router.post("/{match_result_id}/decision", response_model=ReviewResponse)
def submit_review(
    match_result_id: UUID,
    request: ReviewRequest,
    db: Session = Depends(get_db),
):
    if request.match_result_id != match_result_id:
        raise HTTPException(
            status_code=422,
            detail="Path match_result_id does not match request body",
        )

    # Find the AI match result
    match_result = (
        db.query(MatchResult)
        .filter(MatchResult.match_result_id == match_result_id)
        .first()
    )

    if not match_result:
        raise HTTPException(
            status_code=404,
            detail="Match result not found",
        )

    try:
        linked_concord_patient_id = apply_reviewed_identity_decision(
            db,
            match_result.source_a_record_id,
            match_result.source_b_record_id,
            request.human_decision,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    # Create human review record
    review = ReviewRecord(
        match_result_id=match_result_id,
        ai_decision=match_result.decision,
        human_decision=request.human_decision,
        correction=request.correction,
        final_decision=request.human_decision,
        reviewer=request.reviewer,
        reviewed_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    return ReviewResponse(
        review_id=review.review_id,
        match_result_id=review.match_result_id,
        ai_decision=review.ai_decision,
        human_decision=review.human_decision,
        correction=review.correction,
        final_decision=review.final_decision,
        reviewer=review.reviewer,
        linked_concord_patient_id=linked_concord_patient_id,
    )