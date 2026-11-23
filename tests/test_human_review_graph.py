
from datetime import date

import pytest

from ai.llm.nemotron import NemotronLLM
from app.schemas.common_patient import CommonPatient
from app.services.ai_matching import run_patient_matching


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
    # Mock the active LLM adapter
    def generate(_self, _prompt):
        return (
            f"Decision: {decision}\n"
            "Confidence: 0.82\n"
            "Reason: Identity evidence was reviewed."
        )

    monkeypatch.setattr(NemotronLLM, "generate", generate)

    # Construct decision-specific patient fixtures
    if decision == "MATCH":

        patient_a = CommonPatient(
            source_patient_id="hospital-a-1",
            concord_patient_id="concord-a-1",
            first_name="Ari",
            last_name="Example",
            date_of_birth=date(1990, 1, 1),
            gender="female",
            phone="9876543210",
        )

        patient_b = CommonPatient(
            source_patient_id="hospital-b-1",
            concord_patient_id="concord-b-1",
            first_name="Ari",
            last_name="Example",
            date_of_birth=date(1990, 1, 1),
            gender="female",
            phone="9876543210",
        )

    elif decision == "NO_MATCH":

        patient_a = CommonPatient(
            source_patient_id="hospital-a-1",
            concord_patient_id="concord-a-1",
            first_name="Ari",
            last_name="Example",
            date_of_birth=date(1990, 1, 1),
            gender="female",
        )

        patient_b = CommonPatient(
            source_patient_id="hospital-b-1",
            concord_patient_id="concord-b-1",
            first_name="Ravi",
            last_name="Different",
            date_of_birth=date(1995, 5, 5),
            gender="male",
        )

    else:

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

    # Verify AI and deterministic decision
    assert result["match_result"] == decision
    assert result["final_decision"] == expected_final
    assert result["awaiting_human_review"] is expected_pending