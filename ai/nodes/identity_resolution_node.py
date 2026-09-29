def identity_resolution_node(state):
    patient_a = state["patient_a"]
    patient_b = state["patient_b"]

    comparison = {}

    for field in patient_a:
        if field in patient_b:
            comparison[field] = {
                "patient_a": patient_a[field],
                "patient_b": patient_b[field],
                "match": patient_a[field] == patient_b[field]
            }

    return {
        **state,
        "comparison": comparison
    }
