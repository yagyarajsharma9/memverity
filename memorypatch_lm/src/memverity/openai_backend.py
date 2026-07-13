from __future__ import annotations

from typing import Any

import requests

from .llm_backend import LLMBackend


class OpenAIBackend(LLMBackend):
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080",
        api_key: str = "none",
        model_name: str = "default",
        max_new_tokens: int = 256,
        temperature: float = 0.0,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model_name = model_name
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature

    @property
    def endpoint(self) -> str:
        if self.base_url.endswith("/v1"):
            return f"{self.base_url}/chat/completions"
        return f"{self.base_url}/v1/chat/completions"

    def generate(self, prompt: str) -> str:
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a precise information extraction and reasoning engine. "
                        "Return only the requested answer."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "max_tokens": self.max_new_tokens,
            "temperature": self.temperature,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            response = requests.post(
                self.endpoint,
                headers=headers,
                json=payload,
                timeout=120,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            detail = ""
            if exc.response is not None:
                detail = f" Response: {exc.response.text[:500]}"
            raise RuntimeError(
                f"OpenAI-compatible request to {self.endpoint} failed: {exc}.{detail}"
            ) from exc

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(
                f"OpenAI-compatible server returned an invalid chat completion: {response.text[:500]}"
            ) from exc
        if not isinstance(content, str):
            raise RuntimeError("OpenAI-compatible server returned non-text message content.")
        return content.strip()
