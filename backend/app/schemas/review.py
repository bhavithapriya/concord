from uuid import UUID

from pydantic import BaseModel


class ReviewRequest(BaseModel):
    match_result_id: UUID
    human_decision: str
    correction: str | None = None
    reviewer: str | None = None


class ReviewResponse(BaseModel):
    review_id: UUID
    match_result_id: UUID
    ai_decision: str
    human_decision: str
    correction: str | None = None
    final_decision: str
    reviewer: str | None = None