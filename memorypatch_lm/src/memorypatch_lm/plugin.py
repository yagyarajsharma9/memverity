from __future__ import annotations

from .agent import OpenWorldMemoryPatchAgent
from .llm_backend import LLMAnalyzer
from .openai_backend import OpenAIBackend
from .schema import RouteDecision


class MemoryPatchPlugin:
    """Thin local wrapper around the open-world verified-memory agent."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080",
        api_key: str = "none",
        model_name: str = "default",
        max_new_tokens: int = 128,
        temperature: float = 0.0,
        use_guardrails: bool = True,
    ):
        backend = OpenAIBackend(
            base_url=base_url,
            api_key=api_key,
            model_name=model_name,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
        )
        self.analyzer = LLMAnalyzer(backend, use_guardrails=use_guardrails)
        self.agent = OpenWorldMemoryPatchAgent(self.analyzer)

    def remember(self, text: str) -> dict:
        return self.agent.respond(text)

    def answer(self, question: str) -> str:
        return self.agent.respond(question)["answer"]

    def route(self, text: str) -> RouteDecision:
        return self.analyzer.route_open_world(text)
