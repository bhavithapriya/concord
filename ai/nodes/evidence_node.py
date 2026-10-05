def evidence_node(state):
    comparison = state["comparison"]

    evidence = []

    for field, result in comparison.items():
        if result["match"]:
            evidence.append(
                f"{field} matches between the two patient records."
            )
        else:
            evidence.append(
                f"{field} does not exactly match between the two patient records."
            )

    return {
        **state,
        "evidence": evidence
    }
##ka