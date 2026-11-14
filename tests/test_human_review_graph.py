from datetime import date

import pytest

from ai.llm.ling import LingLLM
from backend.app.schemas.common_patient import CommonPatient
from backend.app.services.ai_matching import run_patient_matching


@pytest.mark.parametrize(
    ("decision", "expected_final", "expected_pending"),
    [
        ("MATCH", "MATCH", False),
        ("NO_MATCH", "NO_MATCH", False),
        ("REVIEW", None, True),
    ],
)
def test_graph_routes_decisions_without_auto_resolving_review(
    monkeypatch,
    decision,
    expected_final,
    expected_pending,
):
    def generate(_self, _prompt):
        return (
            f"Decision: {decision}\n"
            "Confidence: 0.82\n"
            "Reason: Identity evidence was reviewed."
        )

    monkeypatch.setattr(LingLLM, "generate", generate)

    patient_a = CommonPatient(
        source_patient_id="hospital-a-1",
        concord_patient_id="concord-a-1",
        first_name="Ari",
        last_name="Example",
        date_of_birth=date(1990, 1, 1),
        gender="unknown",
    )
    patient_b = CommonPatient(
        source_patient_id="hospital-b-1",
        concord_patient_id="concord-b-1",
        first_name="Ari",
        last_name="Example",
        date_of_birth=date(1990, 1, 1),
        gender="unknown",
    )

    result = run_patient_matching(patient_a, patient_b)

    assert result["match_result"] == decision
    assert result["final_decision"] == expected_final
    assert result["awaiting_human_review"] is expected_pending
    assert result["review_status"] == (
        "PENDING" if expected_pending else "NOT_REQUIRED"
    )
    assert result["confidence"] == 0.82
    assert result["comparison"]["first_name"]["match"] is True
    assert result["evidence"]
    assert result["llm_reason"] == "Identity evidence was reviewed."
