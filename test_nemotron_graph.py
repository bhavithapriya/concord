
from ai.agent.graph import graph


# Synthetic Patient A
patient_a = {
    "first_name": "Anita",
    "last_name": "Rao",
    "date_of_birth": "1998-04-12",
    "gender": "Female",
    "phone": "9876543210"
}

# Synthetic Patient B
patient_b = {
    "first_name": "Anita",
    "last_name": "Rao",
    "date_of_birth": "1998-04-12",
    "gender": "Female",
    "phone": "9876543299"
}


# Initial LangGraph state
initial_state = {
    "patient_a": patient_a,
    "patient_b": patient_b,
    "comparison": {},
    "evidence": [],
    "llm_response": "",
    "match_result": "",
    "confidence": 0.0
}


# Execute complete LangGraph workflow
print("\nStarting CONCORD patient matching...")

result = graph.invoke(initial_state)
print("\n========== DEBUG STATE ==========")
print("LLM reason:", repr(result.get("llm_reason")))
print("LLM response:", repr(result.get("llm_response")))
print("All state keys:", list(result.keys()))


# Display results
print("\n========== CONCORD RESULT ==========")

print("Decision:", result["match_result"])
print("Confidence:", result["confidence"])
print("Reason:", result.get("llm_reason", "Not available"))

print("\n========== COMPARISON EVIDENCE ==========")

for field, details in result["comparison"].items():
    print(
        f"{field}: "
        f"Patient A={details['patient_a']} | "
        f"Patient B={details['patient_b']} | "
        f"Match={details['match']}"
    )

print("\n========== GENERATED EVIDENCE ==========")

for item in result["evidence"]:
    print("-", item)

print("\n========== RAW LLM RESPONSE ==========")
print(result["llm_response"])
print("Reason:", result.get("llm_reason", "Not available"))
