"""OpenAI text to speech provider."""

from __future__ import annotations

import os
from pathlib import Path

import requests

from yt_autopilot.tts.base import TTSError, TTSProvider

API_URL = "https://api.openai.com/v1/audio/speech"


class OpenAITTS(TTSProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4o-mini-tts",
        voice: str = "alloy",
        timeout: int = 120,
    ):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model = model
        self.voice = voice
        self.timeout = timeout
        if not self.api_key:
            raise TTSError("OPENAI_API_KEY is not set")

    def synthesize(self, text: str, out_path: str | Path, *, voice: str | None = None) -> Path:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"model": self.model, "voice": voice or self.voice, "input": text}
        try:
            resp = requests.post(API_URL, headers=headers, json=payload, timeout=self.timeout)
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise TTSError(f"openai tts failed: {exc}") from exc
        out = Path(out_path)
        out.write_bytes(resp.content)
        return out
