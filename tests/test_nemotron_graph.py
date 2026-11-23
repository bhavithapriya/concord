import os
import pytest

from ai.agent.graph import graph
from ai.llm.nemotron import NemotronLLM


PATIENT_A_SAMPLE = {
    "first_name": "Anita",
    "last_name": "Rao",
    "date_of_birth": "1998-04-12",
    "gender": "Female",
    "phone": "9876543210",
}

PATIENT_B_SAMPLE = {
    "first_name": "Anita",
    "last_name": "Rao",
    "date_of_birth": "1998-04-12",
    "gender": "Female",
    "phone": "9876543299",
}


def _build_initial_state():
    return {
        "patient_a": dict(PATIENT_A_SAMPLE),
        "patient_b": dict(PATIENT_B_SAMPLE),
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }


def test_nemotron_graph_workflow_offline(monkeypatch):
    """Offline unit test: verify LangGraph workflow execution with mocked Nemotron LLM."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock-test-key-for-nemotron-graph")

    def mock_generate(self, prompt):
        return (
            "Decision: REVIEW\n"
            "Confidence: 0.70\n"
            "Reason: First and last name match, but phone numbers differ."
        )

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    initial_state = _build_initial_state()
    result = graph.invoke(initial_state)

    assert result["match_result"] in ("MATCH", "REVIEW", "NO_MATCH")
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["comparison"]["first_name"]["match"] is True
    assert result["comparison"]["last_name"]["match"] is True
    assert result["comparison"]["phone"]["match"] is False
    assert len(result["evidence"]) > 0
    assert result["awaiting_human_review"] is True
    assert result["review_status"] == "PENDING"


@pytest.mark.live_llm
def test_nemotron_graph_workflow_live():
    """Live network test: execute complete LangGraph workflow against live Nemotron LLM."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        pytest.skip("OPENROUTER_API_KEY not configured; skipping live Nemotron graph test.")

    initial_state = _build_initial_state()
    result = graph.invoke(initial_state)
    assert result["match_result"] in ("MATCH", "REVIEW", "NO_MATCH")
    assert 0.0 <= result["confidence"] <= 1.0


if __name__ == "__main__":
    initial_state = _build_initial_state()
    print("\nStarting CONCORD patient matching...")
    result = graph.invoke(initial_state)

    print("\n========== CONCORD RESULT ==========")
    print("Decision:", result["match_result"])
    print("Confidence:", result["confidence"])
    print("Reason:", result.get("llm_reason", "Not available"))

    print("\n========== COMPARISON EVIDENCE ==========")
    for field, details in result["comparison"].items():
        print(
            f"{field}: "
            f"Patient A={details['patient_a']} | "
            f"Patient B={details['patient_b']} | "
            f"Match={details['match']}"
        )

    print("\n========== GENERATED EVIDENCE ==========")
    for item in result["evidence"]:
        print("-", item)

    print("\n========== RAW LLM RESPONSE ==========")
    print(result.get("llm_response"))
