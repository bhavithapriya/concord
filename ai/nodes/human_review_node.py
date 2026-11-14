def human_review_node(state):
    return {
        **state,
        "final_decision": None,
        "awaiting_human_review": True,
        "review_status": "PENDING",
    }