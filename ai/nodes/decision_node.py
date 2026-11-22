def decision_node(state):
    comparison = state.get("comparison", {})

    # Preserve REVIEW when the LLM fails or returns an invalid response.
    llm_reason = state.get("llm_reason", "")

    if (
        state.get("match_result") == "REVIEW"
        and (
            llm_reason.startswith("LLM unavailable or failed:")
            or llm_reason in (
                "Invalid or missing LLM decision.",
                "Invalid LLM confidence value."
            )
        )
    ):
        decision = "REVIEW"
        confidence = 0.0

    else:

        def matches(field):
            return comparison.get(field, {}).get("match")

        name_conflict = (
            matches("first_name") is False
            and matches("last_name") is False
        )

        dob_conflict = matches("date_of_birth") is False

        if name_conflict and dob_conflict:
            decision = "NO_MATCH"

        elif (
            matches("first_name") is True
            and matches("last_name") is True
            and matches("date_of_birth") is True
            and (
                matches("phone") is True
                or matches("email") is True
            )
            and not any(
                details.get("match") is False
                for details in comparison.values()
            )
        ):
            decision = "MATCH"

        else:
            decision = "REVIEW"

        confidence = state.get("confidence", 0.0)

        try:
            confidence = float(confidence)

            if not 0.0 <= confidence <= 1.0:
                raise ValueError

        except (ValueError, TypeError):
            confidence = 0.0
            decision = "REVIEW"

    print("Match Result:", decision)
    print("Confidence:", confidence)

    awaiting_review = decision == "REVIEW"

    return {
        **state,
        "match_result": decision,
        "confidence": confidence,
        "final_decision": None if awaiting_review else decision,
        "awaiting_human_review": awaiting_review,
        "review_status": "PENDING" if awaiting_review else "NOT_REQUIRED",
    }