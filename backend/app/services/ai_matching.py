from typing import Any

from backend.app.schemas.common_patient import CommonPatient


def run_patient_matching(
    patient_a: CommonPatient,
    patient_b: CommonPatient,
) -> dict[str, Any]:
    """
    Send two normalized CommonPatient records
    through Concord's LangGraph AI workflow.
    """

    from ai.agent.graph import graph

    initial_state = {
        "patient_a": patient_a.model_dump(mode="json"),
        "patient_b": patient_b.model_dump(mode="json"),
        "comparison": {},
        "evidence": [],
        "match_result": "",
        "confidence": 0.0,
    }

    result = graph.invoke(initial_state)

    return {
        "patient_a": result["patient_a"],
        "patient_b": result["patient_b"],
        "comparison": result["comparison"],
        "evidence": result["evidence"],
        "match_result": result["match_result"],
        "confidence": result["confidence"],
    }