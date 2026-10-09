from abc import ABC, abstractmethod


class LLM(ABC):
    """
    Provider-agnostic interface for the healthcare LLM.

    The AI Agent should interact with this interface,
    not directly with Vertex AI or another provider.
    """

    @abstractmethod
    def generate(self, prompt: str) -> str:
        """
        Generate a response from the configured LLM.

        Args:
            prompt: Input prompt for the LLM.

        Returns:
            Generated text response.
        """
        pass
    