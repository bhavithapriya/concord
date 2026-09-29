def decision_node(state):
    comparison = state["comparison"]

    total_fields = len(comparison)
    matched_fields = sum(
        1 for result in comparison.values()
        if result["match"]
    )

    if total_fields == 0:
        match_result = "REVIEW"
        confidence = 0.0

    else:
        confidence = matched_fields / total_fields

        if confidence == 1.0:
            match_result = "MATCH"
        elif confidence == 0.0:
            match_result = "NO_MATCH"
        else:
            match_result = "REVIEW"

    print("Match Result:", match_result)
    print("Confidence:", confidence)

    return {
        **state,
        "match_result": match_result,
        "confidence": confidence
    }

##bhavitha