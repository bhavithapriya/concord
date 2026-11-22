from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ReviewRequest(BaseModel):
    match_result_id: UUID | None = None
    human_decision: Literal["MATCH", "NO_MATCH"]
    correction: str | None = None
    reviewer: str | None = None

    @field_validator("human_decision", mode="before")
    @classmethod
    def normalize_human_decision(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        decision = value.strip().upper().replace("-", "_").replace(" ", "_")
        if decision in {"NON_MATCH", "NOT_MATCH"}:
            decision = "NO_MATCH"
        if decision not in {"MATCH", "NO_MATCH"}:
            raise ValueError("human_decision must be MATCH or NO_MATCH")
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
    reviewed_at: datetime | None = None


class PendingReviewCase(BaseModel):
    match_result_id: UUID
    concord_patient_id_a: UUID
    concord_patient_id_b: UUID
    ai_decision: str
    confidence: float
    matched_fields: list[str]
    conflicting_fields: list[str]
    reason: str | None = None
    created_at: datetime


class PendingReviewQueue(BaseModel):
    items: list[PendingReviewCase]
    limit: int
    offset: int


class FeedbackRequest(BaseModel):
    feedback_type: str = Field(min_length=1, max_length=30)
    feedback_text: str | None = None

    @field_validator("feedback_type")
    @classmethod
    def feedback_type_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("feedback_type must not be blank")
        return value


class FeedbackResponse(BaseModel):
    feedback_id: UUID
    review_id: UUID
    feedback_type: str
    feedback_text: str | None = None
    created_at: datetime


class FeedbackListResponse(BaseModel):
    items: list[FeedbackResponse]
