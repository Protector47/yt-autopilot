"""Offline TTS.

Uses pyttsx3 (espeak) when it is installed, which produces real local speech
with no network. When no local engine is available it writes a timed silent
narration track sized to the text, so video assembly still produces a real,
playable MP4 with correctly timed slides. This keeps the toolkit and its tests
working with zero dependencies and zero network.
"""

from __future__ import annotations

from pathlib import Path

from yt_autopilot.tts.base import TTSProvider
from yt_autopilot.utils import estimate_seconds, run_ffmpeg


class OfflineTTS(TTSProvider):
    name = "offline"

    def __init__(self, prefer_engine: bool = True):
        self.prefer_engine = prefer_engine

    def _try_engine(self, text: str, out: Path) -> bool:
        if not self.prefer_engine:
            return False
        try:
            import pyttsx3
        except Exception:
            return False
        try:
            engine = pyttsx3.init()
            engine.save_to_file(text, str(out))
            engine.runAndWait()
            return out.exists() and out.stat().st_size > 0
        except Exception:
            return False

    def synthesize(self, text: str, out_path: str | Path, *, voice: str | None = None) -> Path:
        out = Path(out_path)
        if out.suffix.lower() == ".wav" and self._try_engine(text, out):
            return out
        duration = estimate_seconds(text)
        run_ffmpeg(
            [
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=mono:sample_rate=44100",
                "-t",
                f"{duration:.2f}",
                "-c:a",
                "pcm_s16le" if out.suffix.lower() == ".wav" else "aac",
                str(out),
            ]
        )
        return out
