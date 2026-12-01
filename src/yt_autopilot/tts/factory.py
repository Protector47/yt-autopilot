"""Select a TTS provider by name."""

from __future__ import annotations

from yt_autopilot.tts.base import TTSError, TTSProvider
from yt_autopilot.tts.offline import OfflineTTS

TTS_NAMES = ("offline", "gtts", "elevenlabs", "openai")


def get_tts(name: str | None = None, **kwargs) -> TTSProvider:
    name = (name or "offline").lower()
    if name == "offline":
        return OfflineTTS(**kwargs)
    if name == "gtts":
        from yt_autopilot.tts.gtts_provider import GTTSProvider

        return GTTSProvider(**kwargs)
    if name == "elevenlabs":
        from yt_autopilot.tts.elevenlabs import ElevenLabsTTS

        return ElevenLabsTTS(**kwargs)
    if name == "openai":
        from yt_autopilot.tts.openai_tts import OpenAITTS

        return OpenAITTS(**kwargs)
    raise TTSError(f"unknown tts provider '{name}', choose one of {TTS_NAMES}")
