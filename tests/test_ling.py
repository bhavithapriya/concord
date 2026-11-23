import os
import pytest

from ai.llm.ling import LingLLM
from ai.llm.inference import build_patient_matching_prompt


SAMPLE_PATIENT_A = {
    "Name": "Ananya Reddy",
    "Date of Birth": "2001-05-14",
    "Gender": "Female",
    "Phone": "9876543210",
    "Email": "ananya.reddy@gmail.com",
}

SAMPLE_PATIENT_B = {
    "Name": "Ananya Reddy",
    "Date of Birth": "2001-05-14",
    "Gender": "Female",
    "Phone": "9876543210",
    "Email": "ananya.r@gmail.com",
}

SAMPLE_COMPARISON = {
    "Name": {"patient_a": "Ananya Reddy", "patient_b": "Ananya Reddy", "match": True},
    "Date of Birth": {"patient_a": "2001-05-14", "patient_b": "2001-05-14", "match": True},
    "Gender": {"patient_a": "Female", "patient_b": "Female", "match": True},
    "Phone": {"patient_a": "9876543210", "patient_b": "9876543210", "match": True},
    "Email": {"patient_a": "ananya.reddy@gmail.com", "patient_b": "ananya.r@gmail.com", "match": False},
}

SAMPLE_EVIDENCE = [
    "Name matches between the two patient records.",
    "Date of Birth matches between the two patient records.",
    "Gender matches between the two patient records.",
    "Phone matches between the two patient records.",
    "Email does not exactly match between the two patient records.",
]


def test_ling_patient_matching_offline(monkeypatch):
    """Offline unit test: verify Ling prompt generation and adapter invocation."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock-test-key-for-ling-unit-test")

    def mock_generate(self, prompt_text):
        assert "Ananya Reddy" in prompt_text
        return (
            "Decision: MATCH\n"
            "Confidence: 0.90\n"
            "Reason: Core demographic fields match."
        )

    monkeypatch.setattr(LingLLM, "generate", mock_generate)

    ling = LingLLM()
    prompt = build_patient_matching_prompt(
        patient_a=SAMPLE_PATIENT_A,
        patient_b=SAMPLE_PATIENT_B,
        comparison=SAMPLE_COMPARISON,
        evidence=SAMPLE_EVIDENCE,
    )

    assert "Ananya Reddy" in prompt
    assert "9876543210" in prompt

    response = ling.generate(prompt)
    assert "Decision: MATCH" in response
    assert "Confidence: 0.90" in response


@pytest.mark.live_llm
def test_ling_patient_matching_live():
    """Live network test: verify real Ling LLM response against OpenRouter."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        pytest.skip("OPENROUTER_API_KEY not configured; skipping live Ling test.")

    ling = LingLLM()
    prompt = build_patient_matching_prompt(
        patient_a=SAMPLE_PATIENT_A,
        patient_b=SAMPLE_PATIENT_B,
        comparison=SAMPLE_COMPARISON,
        evidence=SAMPLE_EVIDENCE,
    )
    response = ling.generate(prompt)
    assert response and len(response.strip()) > 0


if __name__ == "__main__":
    ling = LingLLM()
    prompt = build_patient_matching_prompt(
        patient_a=SAMPLE_PATIENT_A,
        patient_b=SAMPLE_PATIENT_B,
        comparison=SAMPLE_COMPARISON,
        evidence=SAMPLE_EVIDENCE,
    )
    response = ling.generate(prompt)
    print("\n--- LING PATIENT MATCHING RESULT ---")
    print(response)
