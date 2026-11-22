def evidence_node(state):

    comparison = state["comparison"]

    evidence = []

    for field, result in comparison.items():

        match_status = result["match"]

        if match_status is True:
            evidence.append(
                f"{field} matches between the two patient records."
            )

        elif match_status is False:
            evidence.append(
                f"{field} CONFLICT: values differ between the two patient records."
            )

        else:
            evidence.append(
                f"{field} is UNKNOWN because information is missing."
            )

    return {
        **state,
        "evidence": evidence
    }