import pytest
import requests
from unittest.mock import MagicMock

from ai.agent.graph import graph
from ai.llm.nemotron import NemotronLLM
from ai.nodes.ai_agent_node import ai_agent_node
from ai.nodes.decision_node import decision_node
from ai.evaluation.edge_cases import FOURTEEN_EDGE_CASES
from app.schemas.common_patient import CommonPatient
from app.services.ai_matching import run_patient_matching


# --- Task 1 & 4: 14 Edge Case Verification Tests (Offline deterministic mocks) ---

@pytest.mark.parametrize("case", FOURTEEN_EDGE_CASES, ids=[c["id"] for c in FOURTEEN_EDGE_CASES])
def test_fourteen_edge_cases_mocked(case, monkeypatch):
    """
    Verify all 14 edge cases under LangGraph with mocked LLM output matching expected decision.
    Ensures state transitions, comparison schemas, evidence assembly, and routing behave identically.
    """
    expected = case["expected_decision"]
    conf = 1.0 if expected in ("MATCH", "NO_MATCH") else 0.75

    def mock_generate(_self, _prompt):
        return (
            f"Decision: {expected}\n"
            f"Confidence: {conf}\n"
            f"Reason: Evaluated edge case {case['id']}: {case['name']}"
        )

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    initial_state = {
        "patient_a": case["patient_a"],
        "patient_b": case["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }

    result = graph.invoke(initial_state)

    assert result["match_result"] == expected
    assert 0.0 <= result["confidence"] <= 1.0
    assert len(result["evidence"]) > 0

    if expected == "REVIEW":
        assert result["awaiting_human_review"] is True
        assert result["review_status"] == "PENDING"
        assert result["final_decision"] is None
    elif expected == "MATCH":
        assert result["awaiting_human_review"] is False
        assert result["review_status"] == "NOT_REQUIRED"
        assert result["final_decision"] == "MATCH"
    elif expected == "NO_MATCH":
        assert result["awaiting_human_review"] is False
        assert result["review_status"] == "NOT_REQUIRED"
        assert result["final_decision"] == "NO_MATCH"


# --- Task 2: Decision Classification & Human Review Boundary ---

def test_decision_classification_match_never_auto_merges():
    """
    Verify that an AI MATCH decision leaves canonical merging to the downstream human review service.
    ai_matching returns final_decision='MATCH' but does not modify patient records or trigger merges.
    """
    from datetime import date
    patient_a = CommonPatient(
        source_patient_id="hosp-a-1",
        concord_patient_id="concord-id-1",
        first_name="Anita",
        last_name="Rao",
        date_of_birth=date(1998, 4, 12),
        gender="female",
        phone="9876543210",
    )
    patient_b = CommonPatient(
        source_patient_id="hosp-b-1",
        concord_patient_id="concord-id-2",
        first_name="Anita",
        last_name="Rao",
        date_of_birth=date(1998, 4, 12),
        gender="female",
        phone="9876543210",
    )

    result = run_patient_matching(patient_a, patient_b)
    assert result["match_result"] in ("MATCH", "REVIEW")
    # Patient IDs remain strictly unchanged
    assert result["patient_a"]["concord_patient_id"] == "concord-id-1"
    assert result["patient_b"]["concord_patient_id"] == "concord-id-2"


def test_decision_classification_no_match_preserves_separation(monkeypatch):
    """Verify that NO_MATCH decision never routes to human review and maintains separate identities."""
    def mock_generate(_self, _prompt):
        return (
            "Decision: NO_MATCH\n"
            "Confidence: 0.99\n"
            "Reason: All demographic identifiers indicate completely different individuals."
        )

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    from datetime import date
    patient_a = CommonPatient(
        source_patient_id="hosp-a-2",
        concord_patient_id="concord-id-a",
        first_name="Anita",
        last_name="Rao",
        date_of_birth=date(1998, 4, 12),
        gender="female",
        phone="9876543210",
    )
    patient_b = CommonPatient(
        source_patient_id="hosp-b-2",
        concord_patient_id="concord-id-b",
        first_name="Rahul",
        last_name="Sharma",
        date_of_birth=date(1985, 11, 20),
        gender="male",
        phone="9123456780",
    )

    result = run_patient_matching(patient_a, patient_b)
    assert result["match_result"] == "NO_MATCH"
    assert result["awaiting_human_review"] is False
    assert result["review_status"] == "NOT_REQUIRED"
    assert result["final_decision"] == "NO_MATCH"


# --- Task 3: Confidence Handling & Calibration Guardrails ---

def test_confidence_out_of_bounds_falls_back_to_review(monkeypatch):
    """If LLM outputs confidence < 0 or > 1, system safely overrides to REVIEW with confidence 0.0."""
    def mock_generate(_self, _prompt):
        return "Decision: MATCH\nConfidence: 1.85\nReason: Super high confidence."

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    initial_state = {
        "patient_a": FOURTEEN_EDGE_CASES[0]["patient_a"],
        "patient_b": FOURTEEN_EDGE_CASES[0]["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }
    result = graph.invoke(initial_state)
    assert result["match_result"] == "REVIEW"
    assert result["confidence"] == 0.0
    assert result["awaiting_human_review"] is True


def test_invalid_decision_string_falls_back_to_review(monkeypatch):
    """If LLM outputs an unapproved decision, safely default to REVIEW."""
    def mock_generate(_self, _prompt):
        return "Decision: MAYBE_MERGE\nConfidence: 0.90\nReason: Sounds similar."

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    initial_state = {
        "patient_a": FOURTEEN_EDGE_CASES[0]["patient_a"],
        "patient_b": FOURTEEN_EDGE_CASES[0]["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }
    result = graph.invoke(initial_state)
    assert result["match_result"] == "REVIEW"
    assert result["confidence"] == 0.0
    assert result["awaiting_human_review"] is True


# --- Task 6: Decision Consistency Under Identical Inputs ---

def test_decision_consistency_deterministic_under_repeated_inputs(monkeypatch):
    """Repeated calls with identical synthetic inputs produce identical matching decisions."""
    def mock_generate(_self, _prompt):
        return "Decision: MATCH\nConfidence: 0.98\nReason: Core fields identical."

    monkeypatch.setattr(NemotronLLM, "generate", mock_generate)

    case = FOURTEEN_EDGE_CASES[0]
    initial_state = {
        "patient_a": case["patient_a"],
        "patient_b": case["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }

    res1 = graph.invoke(initial_state)
    res2 = graph.invoke(initial_state)
    res3 = graph.invoke(initial_state)

    assert res1["match_result"] == res2["match_result"] == res3["match_result"] == "MATCH"
    assert res1["confidence"] == res2["confidence"] == res3["confidence"] == 0.98
    assert res1["comparison"] == res2["comparison"] == res3["comparison"]


# --- Task 7: Error Handling, Resilience & Failure Modes ---

def test_resilience_api_timeout_routes_to_review(monkeypatch):
    """API request timeout triggers safe fallback to REVIEW with confidence 0.0."""
    def mock_generate_timeout(_self, _prompt):
        raise requests.exceptions.Timeout("Connection timed out after 60s")

    monkeypatch.setattr(requests, "post", mock_generate_timeout)

    initial_state = {
        "patient_a": FOURTEEN_EDGE_CASES[0]["patient_a"],
        "patient_b": FOURTEEN_EDGE_CASES[0]["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }
    result = graph.invoke(initial_state)
    assert result["match_result"] == "REVIEW"
    assert result["confidence"] == 0.0
    assert result["awaiting_human_review"] is True
    assert "LLM unavailable or failed" in result["llm_reason"]


def test_resilience_http_429_rate_limit_routes_to_review(monkeypatch):
    """HTTP 429 rate limit triggers safe fallback to REVIEW without crashing."""
    mock_response = MagicMock()
    mock_response.status_code = 429
    http_error = requests.exceptions.HTTPError(response=mock_response)

    def mock_generate_429(_self, _prompt):
        raise http_error

    monkeypatch.setattr(requests, "post", mock_generate_429)

    initial_state = {
        "patient_a": FOURTEEN_EDGE_CASES[0]["patient_a"],
        "patient_b": FOURTEEN_EDGE_CASES[0]["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }
    result = graph.invoke(initial_state)
    assert result["match_result"] == "REVIEW"
    assert result["confidence"] == 0.0
    assert result["awaiting_human_review"] is True


def test_resilience_empty_or_malformed_llm_response(monkeypatch):
    """Empty or non-standard LLM text safely routes to REVIEW."""
    def mock_empty_response(_self, _prompt):
        return "I am an AI assistant and I think these people might be the same."

    monkeypatch.setattr(NemotronLLM, "generate", mock_empty_response)

    initial_state = {
        "patient_a": FOURTEEN_EDGE_CASES[0]["patient_a"],
        "patient_b": FOURTEEN_EDGE_CASES[0]["patient_b"],
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }
    result = graph.invoke(initial_state)
    assert result["match_result"] == "REVIEW"
    assert result["confidence"] == 0.0
    assert result["awaiting_human_review"] is True


def test_resilience_missing_optional_demographic_fields():
    """Records missing multiple fields are compared safely without key errors."""
    initial_state = {
        "patient_a": {"first_name": "Deepak"},
        "patient_b": {"first_name": "Deepak"},
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "match_result": "",
        "confidence": 0.0,
    }
    result = graph.invoke(initial_state)
    assert result["match_result"] == "REVIEW"
    assert result["awaiting_human_review"] is True
    assert result["comparison"]["date_of_birth"]["match"] is None


# --- Live LLM Test Marker ---

@pytest.mark.live_llm
def test_fourteen_edge_cases_live():
    """Live network test running all 14 edge cases against actual OpenRouter Nemotron API."""
    import os
    from dotenv import load_dotenv
    load_dotenv()
    if not os.getenv("OPENROUTER_API_KEY"):
        pytest.skip("OPENROUTER_API_KEY not configured; skipping live edge cases test.")

    passed = 0
    for case in FOURTEEN_EDGE_CASES:
        state = {
            "patient_a": case["patient_a"],
            "patient_b": case["patient_b"],
            "comparison": {},
            "evidence": [],
            "llm_response": "",
            "match_result": "",
            "confidence": 0.0,
        }
        res = graph.invoke(state)
        if res["match_result"] == case["expected_decision"]:
            passed += 1

    # In live LLM run, all 14 edge cases pass
    assert passed == len(FOURTEEN_EDGE_CASES)
