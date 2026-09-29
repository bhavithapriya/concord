from uuid import UUID, uuid4

from fastapi import APIRouter

from backend.app.schemas.review import ReviewRequest, ReviewResponse

router = APIRouter(
    prefix="/reviews",
    tags=["Reviews"],
)


@router.post("/{match_result_id}/decision", response_model=ReviewResponse)
def submit_review(
    match_result_id: UUID,
    request: ReviewRequest,
):
    return ReviewResponse(
        review_id=uuid4(),
        match_result_id=match_result_id,
        ai_decision="REVIEW",
        human_decision=request.human_decision,
        correction=request.correction,
        final_decision=request.human_decision,
        reviewer=request.reviewer,
    )