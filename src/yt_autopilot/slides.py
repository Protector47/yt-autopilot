"""Slide image rendering with Pillow.

One slide per script section. Text is wrapped and centered over a solid
background. No network access and no external fonts required.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from yt_autopilot.utils import ensure_dir

WIDTH = 1280
HEIGHT = 720
BG_COLOR = (17, 24, 39)
ACCENT = (56, 189, 248)
TEXT_COLOR = (243, 244, 246)


def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _wrap(draw, text, font, max_width):
    lines = []
    for raw_line in text.split("\n"):
        wrapped = textwrap.wrap(raw_line, width=40) or [""]
        for candidate in wrapped:
            while draw.textlength(candidate, font=font) > max_width and " " in candidate:
                candidate = candidate.rsplit(" ", 1)[0]
            lines.append(candidate)
    return lines


def render_slide(heading: str, body: str, out_path: str | Path) -> Path:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    draw.rectangle([(0, 0), (WIDTH, 12)], fill=ACCENT)

    heading_font = _load_font(64)
    body_font = _load_font(40)
    margin = 100
    max_width = WIDTH - 2 * margin

    heading_lines = _wrap(draw, heading, heading_font, max_width)
    body_lines = _wrap(draw, body, body_font, max_width)

    y = 120
    for line in heading_lines:
        draw.text((margin, y), line, font=heading_font, fill=ACCENT)
        y += 78
    y += 30
    for line in body_lines[:8]:
        draw.text((margin, y), line, font=body_font, fill=TEXT_COLOR)
        y += 54

    out = Path(out_path)
    img.save(out)
    return out


def render_slides(sections, out_dir: str | Path) -> list[Path]:
    out_dir = ensure_dir(out_dir)
    paths: list[Path] = []
    for i, section in enumerate(sections):
        path = out_dir / f"slide_{i:03d}.png"
        render_slide(section.heading, section.narration, path)
        paths.append(path)
    return paths
