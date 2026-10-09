from ai.llm.prompts import PATIENT_MATCHING_PROMPT


def build_patient_matching_prompt(
    patient_a,
    patient_b,
    comparison,
    evidence
):
    prompt = PATIENT_MATCHING_PROMPT.format(
        patient_a=patient_a,
        patient_b=patient_b,
        comparison=comparison,
        evidence=evidence
    )

    return prompt
