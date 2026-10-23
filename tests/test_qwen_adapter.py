from ai.llm.qwen import QwenLLM


qwen = QwenLLM()

response = qwen.generate(
    "Explain in one sentence why patient identity matching is important in healthcare."
)

print("\nQwen response:")
print(response)
