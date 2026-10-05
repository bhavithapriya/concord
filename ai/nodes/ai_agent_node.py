from ai.llm.inference import build_patient_matching_prompt
from ai.llm.qwen import QwenLLM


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

    llm = QwenLLM()

    response = llm.generate(prompt)

    decision = ""
    confidence = 0.0
    reason = ""

    for line in response.splitlines():
        line = line.strip()

        if line.startswith("Decision:"):
            decision = line.replace("Decision:", "", 1).strip()

        elif line.startswith("Confidence:"):
            confidence = float(
                line.replace("Confidence:", "", 1).strip()
            )

        elif line.startswith("Reason:"):
            reason = line.replace("Reason:", "", 1).strip()

    return {
        **state,
        "llm_response": response,
        "match_result": decision,
        "confidence": confidence,
        "llm_reason": reason
    }
