from fastapi import APIRouter

from backend.app.schemas.matching import (
    MatchingRequest,
    MatchingResponse,
)

router = APIRouter(
    prefix="/matching",
    tags=["Matching"],
)


@router.post("/run", response_model=MatchingResponse)
def run_matching(request: MatchingRequest):
    return MatchingResponse(
        match_result_id="00000000-0000-0000-0000-000000000001",
        patient_a_id=request.patient_a_id,
        patient_b_id=request.patient_b_id,
        decision="REVIEW",
        confidence=0.0,
        matched_fields=[],
        conflicting_fields=[],
        terminology_mappings=[],
        reason="AI Agent integration pending.",
    )