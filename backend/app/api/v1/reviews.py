from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.match_result import MatchResult
from backend.app.models.review_record import ReviewRecord
from backend.app.schemas.review import ReviewRequest, ReviewResponse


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

    # Create human review record
    review = ReviewRecord(
        match_result_id=match_result_id,
        ai_decision=match_result.decision,
        human_decision=request.human_decision,
        correction=request.correction,
        final_decision=request.human_decision,
        reviewer=request.reviewer,
        reviewed_at=datetime.utcnow(),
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
    )