"""Assemble narration audio and slides into a playable MP4 with subtitles.

The pipeline is: synthesize per section audio, measure each clip length,
render one slide per section, then mux everything with ffmpeg. An SRT file is
written alongside the video and can optionally be burned into the frames.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from yt_autopilot.slides import render_slide
from yt_autopilot.subtitles import render_srt
from yt_autopilot.tts import TTSProvider, get_tts
from yt_autopilot.utils import ensure_dir, estimate_seconds, run_ffmpeg


@dataclass
class VideoResult:
    video_path: Path
    audio_path: Path
    srt_path: Path
    slide_paths: list[Path]
    duration_seconds: float


def _probe_duration(path: Path) -> float | None:
    if not shutil.which("ffprobe"):
        return None
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)
        return float(data["format"]["duration"])
    except (subprocess.CalledProcessError, KeyError, ValueError, json.JSONDecodeError):
        return None


class VideoAssembler:
    def __init__(self, tts: TTSProvider | None = None, width: int = 1280, height: int = 720):
        self.tts = tts or get_tts("offline")
        self.width = width
        self.height = height

    def assemble(
        self,
        sections,
        out_dir: str | Path,
        *,
        name: str = "video",
        burn_subtitles: bool = False,
        fps: int = 25,
    ) -> VideoResult:
        out_dir = ensure_dir(out_dir)
        work = ensure_dir(Path(out_dir) / "parts")

        clip_audio: list[Path] = []
        durations: list[float] = []
        for i, section in enumerate(sections):
            audio_part = work / f"audio_{i:03d}.wav"
            self.tts.synthesize(section.narration, audio_part)
            duration = _probe_duration(audio_part) or estimate_seconds(section.narration)
            clip_audio.append(audio_part)
            durations.append(round(max(0.5, duration), 2))

        slide_paths: list[Path] = []
        for i, section in enumerate(sections):
            slide = work / f"slide_{i:03d}.png"
            render_slide(section.heading, section.narration, slide)
            slide_paths.append(slide)

        audio_path = Path(out_dir) / f"{name}.wav"
        self._concat_audio(clip_audio, audio_path)

        srt_path = Path(out_dir) / f"{name}.srt"
        srt_path.write_text(render_srt(sections), encoding="utf-8")

        video_path = Path(out_dir) / f"{name}.mp4"
        self._render_video(
            slide_paths, durations, audio_path, srt_path, video_path, burn_subtitles, fps
        )

        total = _probe_duration(video_path) or round(sum(durations), 2)
        return VideoResult(
            video_path=video_path,
            audio_path=audio_path,
            srt_path=srt_path,
            slide_paths=slide_paths,
            duration_seconds=round(total, 2),
        )

    def _concat_audio(self, parts: list[Path], out_path: Path) -> None:
        list_file = out_path.parent / "parts" / "audio_list.txt"
        list_file.write_text(
            "".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8"
        )
        run_ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-c:a",
                "pcm_s16le",
                "-ar",
                "44100",
                "-ac",
                "1",
                str(out_path),
            ]
        )

    def _render_video(
        self,
        slides: list[Path],
        durations: list[float],
        audio_path: Path,
        srt_path: Path,
        out_path: Path,
        burn_subtitles: bool,
        fps: int,
    ) -> None:
        list_file = out_path.parent / "parts" / "slide_list.txt"
        lines = []
        for slide, duration in zip(slides, durations, strict=True):
            lines.append(f"file '{slide.resolve()}'")
            lines.append(f"duration {duration:.2f}")
        if slides:
            lines.append(f"file '{slides[-1].resolve()}'")
        list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        vf = f"scale={self.width}:{self.height},format=yuv420p,fps={fps}"
        if burn_subtitles:
            vf = f"subtitles='{srt_path.resolve()}'," + vf

        run_ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_file),
                "-i",
                str(audio_path),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-shortest",
                str(out_path),
            ]
        )
