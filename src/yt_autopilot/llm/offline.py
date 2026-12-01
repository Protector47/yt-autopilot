"""Deterministic offline provider used as the default fallback.

It performs no network calls. It returns an empty string so callers fall back
to their own deterministic templates. This keeps the toolkit fully usable with
no API keys and makes tests reproducible.
"""

from __future__ import annotations

from yt_autopilot.llm.base import LLMProvider


class OfflineProvider(LLMProvider):
    name = "offline"
    is_offline = True

    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 2000) -> str:
        return ""
