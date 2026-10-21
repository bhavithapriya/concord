import os
import requests
from dotenv import load_dotenv

from ai.llm.model import LLM


load_dotenv()


class QwenLLM(LLM):
    """
    Qwen LLM adapter.

    Connects the provider-agnostic LLM interface
    to Qwen through the OpenRouter API.
    """

    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = "qwen/qwen3.8-27b:free"

    def _offline_fallback(self, prompt: str) -> str:
        """Return a deterministic fallback for local/offline runs."""
        return (
            "Offline fallback response: OPENROUTER_API_KEY is not configured, "
            "so no external LLM request was sent."
        )

    def generate(self, prompt: str) -> str:
        """
        Send a prompt to Qwen through OpenRouter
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

        # Temporary debugging information.
        # This lets us see the actual OpenRouter error
        # instead of only seeing the HTTP status code.
        print("OpenRouter status:", response.status_code)
        print("OpenRouter response:", response.text)

        response.raise_for_status()

        result = response.json()

        return result["choices"][0]["message"]["content"]
