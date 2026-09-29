from uuid import UUID

from pydantic import BaseModel, Field


class MatchingRequest(BaseModel):
    patient_a_id: UUID
    patient_b_id: UUID


class MatchingResponse(BaseModel):
    match_result_id: UUID
    patient_a_id: UUID
    patient_b_id: UUID
    decision: str
    confidence: float = Field(ge=0.0, le=1.0)
    matched_fields: list[str]
    conflicting_fields: list[str]
    terminology_mappings: list[dict]
    reason: str | None = None

    ##bhavitha