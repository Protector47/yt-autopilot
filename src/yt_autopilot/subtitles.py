"""SRT subtitle generation from script sections."""

from __future__ import annotations

import re
from dataclasses import dataclass

from yt_autopilot.utils import estimate_seconds


@dataclass
class Cue:
    index: int
    start: float
    end: float
    text: str


def _format_timestamp(seconds: float) -> str:
    if seconds < 0:
        seconds = 0.0
    millis = int(round(seconds * 1000))
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def build_cues(sections) -> list[Cue]:
    """Create one cue per sentence, timed by narration estimate."""
    cues: list[Cue] = []
    clock = 0.0
    index = 1
    for section in sections:
        for sentence in _sentences(section.narration):
            duration = estimate_seconds(sentence)
            cues.append(Cue(index=index, start=clock, end=clock + duration, text=sentence))
            clock += duration
            index += 1
    return cues


def render_srt(sections) -> str:
    cues = build_cues(sections)
    blocks = []
    for cue in cues:
        blocks.append(
            f"{cue.index}\n"
            f"{_format_timestamp(cue.start)} --> {_format_timestamp(cue.end)}\n"
            f"{cue.text}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")
