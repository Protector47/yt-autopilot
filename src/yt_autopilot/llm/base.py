"""LLM provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod


class LLMError(RuntimeError):
    """Raised when a provider cannot return a completion."""


class LLMProvider(ABC):
    """Minimal text completion interface shared by every backend."""

    name: str = "base"
    is_offline: bool = False

    @abstractmethod
    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 2000) -> str:
        """Return the model response text for a single prompt."""
        raise NotImplementedError
