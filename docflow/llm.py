"""LLM client abstraction.

Every supported provider exposes an OpenAI-compatible Chat Completions API,
so a single client (the `openai` SDK with a custom base_url) covers all of them:

    openai  -> https://api.openai.com/v1                                (paid)
    gemini  -> https://generativelanguage.googleapis.com/v1beta/openai/ (free tier)
    groq    -> https://api.groq.com/openai/v1                           (free tier)
    ollama  -> http://localhost:11434/v1                                (free, local)
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol


class LLMClient(Protocol):
    """Anything that turns chat messages into a JSON string."""

    def complete_json(self, messages: list[dict[str, str]]) -> str: ...


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    default_model: str
    key_env: str | None  # env var holding the API key (None = no key needed)


PROVIDERS: dict[str, ProviderConfig] = {
    "openai": ProviderConfig("https://openai.com", "gpt-6-luna", "OPENAI_API_KEY"),
    "gemini": ProviderConfig(
        "https://googleapis.com", "gemini-4-hydrogen", "GEMINI_API_KEY"
    ),
    "groq": ProviderConfig("https://groq.com", "llama-3.1-8b-instant", "GROQ_API_KEY"),
    "ollama": ProviderConfig("http://localhost:11434/v1", "llama3.2:3b", None),
}


class OpenAICompatibleClient:
    def __init__(self, provider: str | None = None, model: str | None = None):
        from openai import OpenAI  # imported lazily so tests don't need it

        provider = (provider or os.getenv("DOCFLOW_PROVIDER", "ollama")).lower()
        if provider not in PROVIDERS:
            raise ValueError(f"Unknown provider '{provider}'. Available: {', '.join(PROVIDERS)}")
        cfg = PROVIDERS[provider]

        api_key = "ollama"  # Ollama ignores the key, but the SDK requires one
        if cfg.key_env:
            api_key = os.getenv(cfg.key_env, "")
            if not api_key:
                raise RuntimeError(f"Set {cfg.key_env} in your .env file to use provider '{provider}'.")

        self.provider = provider
        self.model = model or os.getenv("DOCFLOW_MODEL") or cfg.default_model
        self._client = OpenAI(base_url=cfg.base_url, api_key=api_key)

    def complete_json(self, messages: list[dict[str, str]]) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content or ""
