import os
import pytest
import requests
from dotenv import load_dotenv

load_dotenv()

PROMPT_CONTENT = """
You are an AI assistant supporting healthcare patient identity resolution.

Determine whether Patient A and Patient B represent the same person.

Use ONLY the information provided below.

Patient A:
Name: Arjun Menon
Date of Birth: 1988-03-21
Gender: Male
Phone: 9845123678
Email: arjun.menon@gmail.com
Address: 22 MG Road, Kochi

Patient B:
Name: Arjun Menon
Date of Birth: 1989-03-21
Gender: Male
Phone: 9845123678
Email: arjun.menon@gmail.com
Address: 22 MG Road, Kochi

Return ONLY this format:

Decision: MATCH / REVIEW / NO_MATCH
Confidence: 0-1
Reason: Brief explanation based only on the supplied evidence.

Do not invent missing information.
"""


def test_openrouter_request_payload_offline():
    """Offline unit test: verify OpenRouter completion payload construction."""
    payload = {
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "messages": [{"role": "user", "content": PROMPT_CONTENT.strip()}],
    }
    assert payload["model"] == "nvidia/nemotron-3-ultra-550b-a55b:free"
    assert "Arjun Menon" in payload["messages"][0]["content"]
    assert "Decision: MATCH / REVIEW / NO_MATCH" in payload["messages"][0]["content"]


@pytest.mark.live_llm
def test_openrouter_api_connectivity():
    """Live network test: verify real HTTP completion against OpenRouter API."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        pytest.skip("OPENROUTER_API_KEY not configured; skipping live OpenRouter test.")

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
            "messages": [{"role": "user", "content": PROMPT_CONTENT}],
        },
        timeout=30,
    )
    assert response.status_code == 200
    data = response.json()
    assert "choices" in data
    assert len(data["choices"]) > 0
    content = data["choices"][0]["message"]["content"]
    assert content and len(content.strip()) > 0


if __name__ == "__main__":
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("OPENROUTER_API_KEY is not set.")
    else:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
                "messages": [{"role": "user", "content": PROMPT_CONTENT}],
            },
        )
        print("Status:", response.status_code)
        print("Response:", response.json())
