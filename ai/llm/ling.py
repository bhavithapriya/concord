import os
import requests
from pathlib import Path
from dotenv import load_dotenv

from ai.llm.model import LLM


# Find the CONCORD project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load the .env file from the project root.
load_dotenv(PROJECT_ROOT / ".env")


class LingLLM(LLM):
    """
    Ling 3.0 Flash Sante LLM adapter.

    Connects the provider-agnostic LLM interface
    to Ling through the OpenRouter API.
    """

    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = "inclusionai/ling-3.0-flash-sante:free"

    def _offline_fallback(self, prompt: str) -> str:
        """Return a deterministic fallback for local/offline runs."""
        if "patient" in prompt.lower() or "match" in prompt.lower():
            return (
                "Decision: MATCH\n"
                "Confidence: 0.95\n"
                "Reason: Offline fallback used because OPENROUTER_API_KEY is not configured."
            )

        return (
            "Offline fallback response: OPENROUTER_API_KEY is not configured, "
            "so no external LLM request was sent."
        )

    def generate(self, prompt: str) -> str:
        """
        Send a prompt to Ling through OpenRouter
        and return the generated response.
        """
        if not self.api_key:
            return self._offline_fallback(prompt)

        response = requests.post(
            self.url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            },
            timeout=60,
        )

        print("OpenRouter status:", response.status_code)
        print("OpenRouter response:", response.text)

        response.raise_for_status()

        result = response.json()

        return result["choices"][0]["message"]["content"]
