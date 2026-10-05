from langgraph.graph import StateGraph, START, END

from ai.agent.state import PatientMatchingState

from ai.nodes.identity_resolution_node import identity_resolution_node
from ai.nodes.evidence_node import evidence_node
from ai.nodes.ai_agent_node import ai_agent_node
from ai.nodes.decision_node import decision_node


builder = StateGraph(PatientMatchingState)

builder.add_node("identity_resolution", identity_resolution_node)

builder.add_node("evidence", evidence_node)

builder.add_node("ai_agent", ai_agent_node)

builder.add_node("decision", decision_node)


builder.add_edge(START, "identity_resolution")

builder.add_edge("identity_resolution", "evidence")

builder.add_edge("evidence", "ai_agent")

builder.add_edge("ai_agent", "decision")

builder.add_edge("decision", END)


graph = builder.compile()