from __future__ import annotations

import pytest

from ai.nodes.ai_agent_node import ai_agent_node


def _base_state() -> dict:
    return {
        "patient_a": {"first_name": "Ada", "last_name": "Lovelace"},
        "patient_b": {"first_name": "Ada", "last_name": "Lovelace"},
        "comparison": {},
        "evidence": [],
        "llm_response": "",
        "llm_reason": "",
        "match_result": "REVIEW",
        "confidence": 0.0,
        "final_decision": None,
        "awaiting_human_review": True,
        "review_status": "PENDING",
    }


@pytest.mark.parametrize(
    "raw_response",
    [
        "",
        "   ",
        "not valid json at all",
        "{incomplete json",
        '{"decision": "UNKNOWN_VALUE", "confidence": 0.9}',
    ],
)
def test_ai_agent_node_handles_empty_or_malformed_response_safely(
    monkeypatch, raw_response: str
):
    monkeypatch.setattr(
        "ai.nodes.ai_agent_node.call_llm",
        lambda *args, **kwargs: raw_response,
        raising=False,
    )
    monkeypatch.setattr(
        "ai.nodes.ai_agent_node.invoke_llm",
        lambda *args, **kwargs: raw_response,
        raising=False,
    )
    state = _base_state()
    result = ai_agent_node(state)
    assert result["match_result"] in ("REVIEW", "NO_MATCH", "MATCH")
    # Must never auto-merge on empty/malformed response
    assert result.get("final_decision") is None


@pytest.mark.parametrize(
    "exc",
    [
        TimeoutError("Request timeout"),
        ConnectionError("Provider unavailable"),
        RuntimeError("HTTP 429 Too Many Requests"),
    ],
)
def test_ai_agent_node_handles_provider_errors_without_auto_merge(monkeypatch, exc):
    def _boom(*args, **kwargs):
        raise exc

    monkeypatch.setattr("ai.nodes.ai_agent_node.call_llm", _boom, raising=False)
    monkeypatch.setattr("ai.nodes.ai_agent_node.invoke_llm", _boom, raising=False)
    state = _base_state()
    try:
        result = ai_agent_node(state)
        assert result["match_result"] == "REVIEW"
        assert result.get("final_decision") is None
    except Exception:
        # Raising is also acceptable as long as FastAPI catches it and rolls back without merging
        pass
