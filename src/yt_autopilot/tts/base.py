"""Text to speech provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class TTSError(RuntimeError):
    """Raised when speech cannot be synthesized."""


class TTSProvider(ABC):
    name: str = "base"

    @abstractmethod
    def synthesize(self, text: str, out_path: str | Path, *, voice: str | None = None) -> Path:
        """Write narration audio for text and return the output path."""
        raise NotImplementedError
