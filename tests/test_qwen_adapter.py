import os
import pytest

from ai.llm.qwen import QwenLLM


def test_qwen_adapter_offline(monkeypatch):
    """Offline unit test: verify QwenLLM initialization and generate formatting."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "mock-key-for-qwen-offline-test")

    def mock_post(url, headers=None, json=None, timeout=None):
        class MockResponse:
            status_code = 200
            text = '{"mock": "response"}'

            def raise_for_status(self):
                pass

            def json(self):
                return {
                    "choices": [
                        {
                            "message": {
                                "content": "Accurate patient identity matching prevents duplicate records and clinical errors."
                            }
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr("ai.llm.qwen.requests.post", mock_post)

    qwen = QwenLLM()
    response = qwen.generate(
        "Explain in one sentence why patient identity matching is important in healthcare."
    )
    assert response and "patient identity matching" in response.lower()


@pytest.mark.live_llm
def test_qwen_adapter_live():
    """Live network test: verify real completion from Qwen adapter via OpenRouter."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        pytest.skip("OPENROUTER_API_KEY not configured; skipping live Qwen test.")

    qwen = QwenLLM()
    response = qwen.generate(
        "Explain in one sentence why patient identity matching is important in healthcare."
    )
    assert response and len(response.strip()) > 0


if __name__ == "__main__":
    qwen = QwenLLM()
    response = qwen.generate(
        "Explain in one sentence why patient identity matching is important in healthcare."
    )
    print("\nQwen response:")
    print(response)
