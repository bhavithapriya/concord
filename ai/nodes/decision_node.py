def decision_node(state):
    decision = state["match_result"]
    confidence = state["confidence"]

    if decision not in {"MATCH", "REVIEW", "NO_MATCH"}:
        decision = "REVIEW"
        confidence = 0.0

    print("Match Result:", decision)
    print("Confidence:", confidence)

    return {
        **state,
        "match_result": decision,
        "confidence": confidence
    }
