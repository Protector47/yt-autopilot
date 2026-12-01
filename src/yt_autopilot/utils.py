"""Small shared helpers with no third party dependencies."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

WORDS_PER_MINUTE = 150


def slugify(text: str, max_len: int = 60) -> str:
    """Turn a title into a filesystem and URL friendly slug."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = text.strip("-")
    if len(text) > max_len:
        text = text[:max_len].rstrip("-")
    return text or "video"


def estimate_seconds(text: str, words_per_minute: int = WORDS_PER_MINUTE) -> float:
    """Estimate narration seconds for a block of text."""
    words = len(re.findall(r"\w+", text))
    if words == 0:
        return 1.0
    return max(1.0, round(words / words_per_minute * 60.0, 2))


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path: str | Path, data: object) -> Path:
    p = Path(path)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def read_json(path: str | Path) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_text(path: str | Path, text: str) -> Path:
    p = Path(path)
    p.write_text(text, encoding="utf-8")
    return p


def extract_json(text: str) -> object:
    """Pull the first JSON object or array out of a model response."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if not match:
        raise ValueError("no JSON found in response")
    return json.loads(match.group(1))


def ffmpeg_available() -> bool:
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            check=True,
        )
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def run_ffmpeg(args: list[str]) -> None:
    """Run ffmpeg with quiet logging and raise on failure."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr.strip()}")
