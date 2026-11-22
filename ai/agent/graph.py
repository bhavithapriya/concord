from ai.agent.state import PatientMatchingState

from ai.nodes.identity_resolution_node import identity_resolution_node
from ai.nodes.evidence_node import evidence_node
from ai.nodes.ai_agent_node import ai_agent_node
from ai.nodes.decision_node import decision_node
from ai.nodes.human_review_node import human_review_node


def route_decision(state):
    decision = state["match_result"]
    if decision == "MATCH":
        return "MATCH"
    if decision == "NO_MATCH":
        return "NO_MATCH"
    return "REVIEW"

try:
    from langgraph.graph import StateGraph, START, END

    builder = StateGraph(PatientMatchingState)
    builder.add_node("identity_resolution", identity_resolution_node)
    builder.add_node("evidence", evidence_node)
    builder.add_node("ai_agent", ai_agent_node)
    builder.add_node("decision", decision_node)
    builder.add_node("human_review", human_review_node)

    builder.add_edge(START, "identity_resolution")
    builder.add_edge("identity_resolution", "evidence")
    builder.add_edge("evidence", "ai_agent")
    builder.add_edge("ai_agent", "decision")
    builder.add_conditional_edges(
        "decision",
        route_decision,
        {
            "MATCH": END,
            "NO_MATCH": END,
            "REVIEW": "human_review",
        },
    )
    builder.add_edge("human_review", END)

    graph = builder.compile()
except ImportError:
    class SimplePipeline:
        def invoke(self, state: dict) -> dict:
            current_state = dict(state)
            for node in [
                identity_resolution_node,
                evidence_node,
                ai_agent_node,
                decision_node,
            ]:
                current_state = node(current_state)
            if route_decision(current_state) == "REVIEW":
                current_state = human_review_node(current_state)
            return current_state

    graph = SimplePipeline()
