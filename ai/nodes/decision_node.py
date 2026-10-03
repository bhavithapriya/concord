def decision_node(state):
    comparison = state["comparison"]

    matched_fields = [
        field
        for field, result in comparison.items()
        if result["match"] is True
    ]

    conflicting_fields = [
        field
        for field, result in comparison.items()
        if result["match"] is False
    ]

    unavailable_fields = [
        field
        for field, result in comparison.items()
        if result["match"] is None
    ]

    known_fields = len(matched_fields) + len(conflicting_fields)

    if known_fields == 0:
        confidence = 0.0
        match_result = "REVIEW"

    else:
        confidence = len(matched_fields) / known_fields

        if len(conflicting_fields) >= 5:
            match_result = "NO_MATCH"

        elif len(conflicting_fields) == 0:
            match_result = "MATCH"

        else:
            match_result = "REVIEW"

    print("Match Result:", match_result)
    print("Confidence:", confidence)
    print("Matched Fields:", matched_fields)
    print("Conflicting Fields:", conflicting_fields)
    print("Unavailable Fields:", unavailable_fields)

    return {
        **state,
        "match_result": match_result,
        "confidence": confidence,
    }