from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai.evaluation.metrics import (
    calculate_clinical_evaluation_metrics,
    generate_evaluation_reports,
)


def test_clinical_metrics_manual_example():
    records = [
        {"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "MATCH", "confidence": 0.95},
        {"case_id": "2", "ground_truth": "TRUE_MATCH", "prediction": "NO_MATCH", "confidence": 0.85},
        {"case_id": "3", "ground_truth": "TRUE_NON_MATCH", "prediction": "NO_MATCH", "confidence": 0.90},
        {"case_id": "4", "ground_truth": "TRUE_NON_MATCH", "prediction": "MATCH", "confidence": 0.82},
        {"case_id": "5", "ground_truth": "AMBIGUOUS", "prediction": "REVIEW", "confidence": 0.55},
        {"case_id": "6", "ground_truth": "TRUE_MATCH", "prediction": "REVIEW", "confidence": 0.60},
    ]
    res = calculate_clinical_evaluation_metrics(records)
    assert res["total_cases"] == 6
    assert res["confusion_matrix"] == {"tp": 1, "tn": 1, "fp": 1, "fn": 1}
    assert res["classification_metrics"]["precision"] == 0.5
    assert res["classification_metrics"]["recall"] == 0.5
    assert res["classification_metrics"]["specificity"] == 0.5
    assert res["classification_metrics"]["f1_score"] == 0.5
    # FMR = 1 / 2 TRUE_NON_MATCH = 0.5; FNMR = 1 / 3 TRUE_MATCH = 0.3333
    assert res["safety_metrics"]["false_match_rate"] == 0.5
    assert res["safety_metrics"]["false_non_match_rate"] == 0.3333
    assert res["review_analysis"]["total_review"] == 2
    assert res["review_analysis"]["appropriate_review"] == 1
    assert res["review_analysis"]["unnecessary_review"] == 1
    assert set(res["confidence_analysis"]["high_confidence_incorrect_cases"]) == {"2", "4"}


def test_empty_dataset_and_zero_denominators():
    empty = calculate_clinical_evaluation_metrics([])
    assert empty["total_cases"] == 0

    only_review = calculate_clinical_evaluation_metrics(
        [{"case_id": "1", "ground_truth": "AMBIGUOUS", "prediction": "REVIEW", "confidence": 0.5}]
    )
    assert only_review["classification_metrics"]["precision"] is None
    assert only_review["safety_metrics"]["false_match_rate"] is None


def test_invalid_or_missing_labels_raise():
    with pytest.raises(ValueError):
        calculate_clinical_evaluation_metrics(
            [{"case_id": "1", "ground_truth": "BAD_LABEL", "prediction": "MATCH"}]
        )
    with pytest.raises(ValueError):
        calculate_clinical_evaluation_metrics(
            [{"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "INVALID"}]
        )


def test_generate_evaluation_reports(tmp_path: Path):
    summary = calculate_clinical_evaluation_metrics(
        [{"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "MATCH", "confidence": 0.9}]
    )
    jpath = tmp_path / "eval.json"
    mpath = tmp_path / "eval.md"
    generate_evaluation_reports(summary, jpath, mpath, mode_label="OFFLINE_MOCKED")
    assert json.loads(jpath.read_text(encoding="utf-8"))["mode"] == "OFFLINE_MOCKED"
    assert "OFFLINE_MOCKED" in mpath.read_text(encoding="utf-8")


def test_automatic_coverage_and_selective_error_rate():
    records = [
        {"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "MATCH", "confidence": 0.95},
        {"case_id": "2", "ground_truth": "TRUE_NON_MATCH", "prediction": "NO_MATCH", "confidence": 0.90},
        {"case_id": "3", "ground_truth": "TRUE_NON_MATCH", "prediction": "MATCH", "confidence": 0.85},
        {"case_id": "4", "ground_truth": "AMBIGUOUS", "prediction": "REVIEW", "confidence": 0.50},
    ]
    res = calculate_clinical_evaluation_metrics(records)
    assert res["total_cases"] == 4
    assert res["automatic_decided_cases"] == 3
    assert res["automatic_decision_coverage"] == 0.75
    assert res["selective_error_rate"] == 0.3333


def test_confidence_bounds_and_missing_confidence():
    with pytest.raises(ValueError):
        calculate_clinical_evaluation_metrics(
            [{"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "MATCH", "confidence": 1.2}]
        )
    with pytest.raises(ValueError):
        calculate_clinical_evaluation_metrics(
            [{"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "MATCH", "confidence": -0.1}]
        )
    missing_conf = calculate_clinical_evaluation_metrics(
        [{"case_id": "1", "ground_truth": "TRUE_MATCH", "prediction": "MATCH", "confidence": None}]
    )
    assert missing_conf["confidence_analysis"]["overall"]["count"] == 0


@pytest.mark.parametrize(
    "mock_decision,mock_conf",
    [
        ("MATCH", 0.94),
        ("NO_MATCH", 0.91),
        ("REVIEW", 0.52),
    ],
)
def test_repeated_input_consistency_mocked(monkeypatch, mock_decision: str, mock_conf: float):
    from ai.nodes.ai_agent_node import ai_agent_node

    payload = json.dumps({"decision": mock_decision, "confidence": mock_conf, "reason": "Deterministic mock"})
    monkeypatch.setattr("ai.nodes.ai_agent_node.call_llm", lambda *a, **kw: payload, raising=False)
    monkeypatch.setattr("ai.nodes.ai_agent_node.invoke_llm", lambda *a, **kw: payload, raising=False)

    base_state = {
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

    runs = [ai_agent_node(dict(base_state)) for _ in range(3)]
    decisions = {r["match_result"] for r in runs}
    confidences = {r["confidence"] for r in runs}
    assert len(decisions) == 1
    assert len(confidences) == 1
    assert all(r.get("final_decision") is None for r in runs)
