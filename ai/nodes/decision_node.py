def decision_node(state):
    decision = state["match_result"]
    confidence = state["confidence"]

    if decision not in {"MATCH", "REVIEW", "NO_MATCH"}:
        decision = "REVIEW"
        confidence = 0.0

    return {
        **state,
        "match_result": decision,
        "confidence": confidence,
        "final_decision": decision if decision != "REVIEW" else None,
        "awaiting_human_review": False,
        "review_status": "NOT_REQUIRED" if decision != "REVIEW" else "PENDING",
    }