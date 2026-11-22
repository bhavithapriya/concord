from typing import TypedDict


class PatientMatchingState(TypedDict):

    patient_a: dict
    patient_b: dict
    comparison: dict
    evidence: list[str]

    llm_response: str
    llm_reason: str

    match_result: str
    confidence: float
    