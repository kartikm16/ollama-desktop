from __future__ import annotations

from agent.core.config import ModelConfig
from agent.models.base import ModelProvider
from agent.models.ollama import OllamaProvider
from agent.models.openai import OpenAICompatibleProvider


def create_provider(config: ModelConfig) -> ModelProvider:
    provider = config.provider.lower()
    if provider == "ollama":
        return OllamaProvider(config)
    if provider in {"openai", "openrouter"}:
        return OpenAICompatibleProvider(config)
    raise ValueError(f"Unsupported model provider: {config.provider}")
