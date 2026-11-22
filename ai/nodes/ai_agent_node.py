from ai.llm.inference import build_patient_matching_prompt
from ai.llm.nemotron import NemotronLLM


def ai_agent_node(state):

    patient_a = state["patient_a"]
    patient_b = state["patient_b"]
    comparison = state["comparison"]
    evidence = state["evidence"]

    prompt = build_patient_matching_prompt(
        patient_a=patient_a,
        patient_b=patient_b,
        comparison=comparison,
        evidence=evidence
    )

    try:
        llm = NemotronLLM()
        response = llm.generate(prompt)

    except Exception as exc:
        return {
            **state,
            "llm_response": "",
            "match_result": "REVIEW",
            "confidence": 0.0,
            "llm_reason": f"LLM unavailable or failed: {type(exc).__name__}"
        }

    decision = ""
    confidence = 0.0
    reason = ""

    for line in response.splitlines():

        line = line.strip()

        if line.lower().startswith("decision:"):
            decision = line.split(":", 1)[1].strip().upper()

        elif line.lower().startswith("confidence:"):
            try:
                confidence = float(line.split(":", 1)[1].strip())
            except ValueError:
                confidence = 0.0

        elif line.lower().startswith("reason:"):
            reason = line.split(":", 1)[1].strip()

    if decision not in ("MATCH", "NO_MATCH", "REVIEW"):
        decision = "REVIEW"
        confidence = 0.0
        reason = "Invalid or missing LLM decision."

    if not 0.0 <= confidence <= 1.0:
        decision = "REVIEW"
        confidence = 0.0
        reason = "Invalid LLM confidence value."

    return {
        **state,
        "llm_response": response,
        "match_result": decision,
        "confidence": confidence,
        "llm_reason": reason
    }