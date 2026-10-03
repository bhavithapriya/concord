def evidence_node(state):
    comparison = state["comparison"]

    evidence = []

    for field, result in comparison.items():
        if result["match"] is True:
            evidence.append(
                f"{field} matches between the two patient records."
            )

        elif result["match"] is False:
            evidence.append(
                f"{field} conflicts between the two patient records."
            )

        else:
            evidence.append(
                f"{field} is unavailable in one of the patient records."
            )

    return {
        **state,
        "evidence": evidence
    }