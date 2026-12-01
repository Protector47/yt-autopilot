"""Google Translate TTS (gTTS). Requires network and the gTTS package."""

from __future__ import annotations

from pathlib import Path

from yt_autopilot.tts.base import TTSError, TTSProvider


class GTTSProvider(TTSProvider):
    name = "gtts"

    def __init__(self, lang: str = "en"):
        self.lang = lang

    def synthesize(self, text: str, out_path: str | Path, *, voice: str | None = None) -> Path:
        try:
            from gtts import gTTS
        except Exception as exc:
            raise TTSError("gTTS is not installed: pip install gTTS") from exc
        out = Path(out_path)
        try:
            gTTS(text=text, lang=voice or self.lang).save(str(out))
        except Exception as exc:
            raise TTSError(f"gTTS failed: {exc}") from exc
        return out
