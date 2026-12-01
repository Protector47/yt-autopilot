"""Select an LLM provider by name or from the environment."""

from __future__ import annotations

import os

from yt_autopilot.llm.base import LLMError, LLMProvider
from yt_autopilot.llm.offline import OfflineProvider

PROVIDER_NAMES = ("anthropic", "openai", "ollama", "offline", "auto")


def get_provider(name: str | None = None, **kwargs) -> LLMProvider:
    """Return a provider instance.

    name="auto" (the default) picks the first backend that has credentials in
    the environment, and falls back to the offline provider when none do.
    A specific name forces that backend and raises LLMError if it cannot start.
    """
    name = (name or "auto").lower()
    if name == "offline":
        return OfflineProvider()
    if name == "anthropic":
        from yt_autopilot.llm.anthropic import AnthropicProvider

        return AnthropicProvider(**kwargs)
    if name == "openai":
        from yt_autopilot.llm.openai import OpenAIProvider

        return OpenAIProvider(**kwargs)
    if name == "ollama":
        from yt_autopilot.llm.ollama import OllamaProvider

        return OllamaProvider(**kwargs)
    if name == "auto":
        return _auto_provider(**kwargs)
    raise LLMError(f"unknown provider '{name}', choose one of {PROVIDER_NAMES}")


def _auto_provider(**kwargs) -> LLMProvider:
    if os.environ.get("ANTHROPIC_API_KEY"):
        from yt_autopilot.llm.anthropic import AnthropicProvider

        return AnthropicProvider(**kwargs)
    if os.environ.get("OPENAI_API_KEY"):
        from yt_autopilot.llm.openai import OpenAIProvider

        return OpenAIProvider(**kwargs)
    return OfflineProvider()
