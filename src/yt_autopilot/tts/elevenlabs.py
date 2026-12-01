"""ElevenLabs TTS provider."""

from __future__ import annotations

import os
from pathlib import Path

import requests

from yt_autopilot.tts.base import TTSError, TTSProvider

DEFAULT_VOICE = "21m00Tcm4TlvDq8ikWAM"
API_BASE = "https://api.elevenlabs.io/v1/text-to-speech"


class ElevenLabsTTS(TTSProvider):
    name = "elevenlabs"

    def __init__(self, api_key: str | None = None, voice: str | None = None, timeout: int = 120):
        self.api_key = api_key or os.environ.get("ELEVENLABS_API_KEY", "")
        self.voice = voice or os.environ.get("ELEVENLABS_VOICE", DEFAULT_VOICE)
        self.timeout = timeout
        if not self.api_key:
            raise TTSError("ELEVENLABS_API_KEY is not set")

    def synthesize(self, text: str, out_path: str | Path, *, voice: str | None = None) -> Path:
        voice_id = voice or self.voice
        headers = {"xi-api-key": self.api_key, "content-type": "application/json"}
        payload = {"text": text, "model_id": "eleven_multilingual_v2"}
        try:
            resp = requests.post(
                f"{API_BASE}/{voice_id}", headers=headers, json=payload, timeout=self.timeout
            )
            resp.raise_for_status()
        except requests.RequestException as exc:
            raise TTSError(f"elevenlabs failed: {exc}") from exc
        out = Path(out_path)
        out.write_bytes(resp.content)
        return out
