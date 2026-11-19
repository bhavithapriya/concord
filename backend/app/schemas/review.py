from uuid import UUID

from pydantic import BaseModel, field_validator


class ReviewRequest(BaseModel):
    match_result_id: UUID
    human_decision: str
    correction: str | None = None
    reviewer: str | None = None

    @field_validator("human_decision")
    @classmethod
    def normalize_human_decision(cls, value: str) -> str:
        decision = value.strip().upper().replace("-", "_").replace(" ", "_")
        if decision in {"NON_MATCH", "NOT_MATCH"}:
            decision = "NO_MATCH"
        if decision not in {"MATCH", "NO_MATCH", "REVIEW"}:
            raise ValueError("human_decision must be MATCH, NO_MATCH, or REVIEW")
        return decision


class ReviewResponse(BaseModel):
    review_id: UUID
    match_result_id: UUID
    ai_decision: str
    human_decision: str
    correction: str | None = None
    final_decision: str
    reviewer: str | None = None
    linked_concord_patient_id: UUID | None = None