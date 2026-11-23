import os
import pytest

from app.services.data_ingestion import (
    load_hospital_a,
    load_hospital_b,
    normalize_hospital_a,
    normalize_hospital_b,
)
from app.services.ai_matching import run_patient_matching
from app.schemas.common_patient import CommonPatient
from ai.llm.nemotron import NemotronLLM


def test_concord_match_case_offline(monkeypatch):
    """Offline unit test: verify data loading, normalization, and matching execution with mocked LLM."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock-test-key-for-match-case")

    def mock_generate(self, prompt):
        return (
            "Decision: MATCH\n"
            "Confidence: 0.95\n"
            "Reason: Core demographic fields match between Hospital A and Hospital B records."
        )

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    # 1. Load Hospital A data
    hospital_a_raw = load_hospital_a()
    hospital_a_records = normalize_hospital_a(hospital_a_raw)

    # 2. Load Hospital B data
    hospital_b_raw = load_hospital_b()
    hospital_b_records = normalize_hospital_b(hospital_b_raw)

    # 3. Select known MATCH pair
    patient_a_dict = next(
        p for p in hospital_a_records if p["source_patient_id"] == "HOSP-A-301"
    )
    patient_b_dict = next(
        p for p in hospital_b_records if p["source_patient_id"] == "HOSP-B-501"
    )

    patient_a = CommonPatient.model_validate(patient_a_dict)
    patient_b = CommonPatient.model_validate(patient_b_dict)

    assert patient_a.source_patient_id == "HOSP-A-301"
    assert patient_b.source_patient_id == "HOSP-B-501"

    # 4. Run Concord AI matching
    result = run_patient_matching(patient_a, patient_b)

    assert result["match_result"] in ("MATCH", "REVIEW")
    assert 0.0 <= result["confidence"] <= 1.0
    assert "comparison" in result
    assert "evidence" in result
    assert len(result["evidence"]) > 0


@pytest.mark.live_llm
def test_concord_match_case_live():
    """Live network test: run full unmocked match case against live Nemotron LLM."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        pytest.skip("OPENROUTER_API_KEY not configured; skipping live match case test.")

    hospital_a_raw = load_hospital_a()
    hospital_a_records = normalize_hospital_a(hospital_a_raw)
    hospital_b_raw = load_hospital_b()
    hospital_b_records = normalize_hospital_b(hospital_b_raw)

    patient_a = CommonPatient.model_validate(
        next(p for p in hospital_a_records if p["source_patient_id"] == "HOSP-A-301")
    )
    patient_b = CommonPatient.model_validate(
        next(p for p in hospital_b_records if p["source_patient_id"] == "HOSP-B-501")
    )

    result = run_patient_matching(patient_a, patient_b)
    assert result["match_result"] in ("MATCH", "REVIEW", "NO_MATCH")
    assert 0.0 <= result["confidence"] <= 1.0


if __name__ == "__main__":
    hospital_a_raw = load_hospital_a()
    hospital_a_records = normalize_hospital_a(hospital_a_raw)
    hospital_b_raw = load_hospital_b()
    hospital_b_records = normalize_hospital_b(hospital_b_raw)

    patient_a = next(
        p for p in hospital_a_records if p["source_patient_id"] == "HOSP-A-301"
    )
    patient_b = next(
        p for p in hospital_b_records if p["source_patient_id"] == "HOSP-B-501"
    )

    patient_a = CommonPatient.model_validate(patient_a)
    patient_b = CommonPatient.model_validate(patient_b)

    result = run_patient_matching(patient_a, patient_b)

    print("\n==============================")
    print("CONCORD MATCH TEST")
    print("==============================")
    print("Hospital A:", patient_a.source_patient_id)
    print("Hospital B:", patient_b.source_patient_id)
    print("\nDecision:", result["match_result"])
    print("Confidence:", result["confidence"])
    print("\nComparison:")
    print(result["comparison"])
    print("\nEvidence:")
    print(result["evidence"])
