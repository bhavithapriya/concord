import os
import requests
from pathlib import Path
from dotenv import load_dotenv

from ai.llm.model import LLM

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class NemotronLLM(LLM):

    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")

        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY was not found.")

        self.url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = "nvidia/nemotron-3-ultra-550b-a55b:free"

    def generate(self, prompt: str) -> str:

        try:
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
                            "content": prompt
                        }
                    ],
                },
                timeout=60,
            )

            response.raise_for_status()

            result = response.json()

            content = result["choices"][0]["message"]["content"]

            if not isinstance(content, str) or not content.strip():
                raise ValueError("The LLM returned empty or invalid content.")

            return content.strip()

        except requests.exceptions.Timeout as exc:
            raise RuntimeError("Nemotron API request timed out.") from exc

        except requests.exceptions.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else "unknown"
            raise RuntimeError(
                f"Nemotron API returned HTTP error: {status_code}"
            ) from exc

        except requests.exceptions.RequestException as exc:
            raise RuntimeError(
                "Nemotron API network request failed."
            ) from exc

        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(
                "Nemotron returned an invalid response format."
            ) from exc