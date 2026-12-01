"""Thumbnail text, image prompt, local renderer, and optional AI image.

The local renderer always works offline with Pillow. The optional image
generator calls the OpenAI images API only when a key is present and the caller
asks for it; it never runs during tests.
"""

from __future__ import annotations

import base64
import os
import textwrap
from dataclasses import asdict, dataclass
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

from yt_autopilot.utils import ensure_dir

WIDTH = 1280
HEIGHT = 720
OPENAI_IMAGE_URL = "https://api.openai.com/v1/images/generations"


@dataclass
class ThumbnailBrief:
    text: str
    image_prompt: str

    def to_dict(self) -> dict:
        return asdict(self)


def build_brief(topic: str, niche: str = "general", tone: str = "bold") -> ThumbnailBrief:
    words = topic.split()
    short = " ".join(words[:4]).upper() if words else topic.upper()
    image_prompt = (
        f"High contrast YouTube thumbnail background for a video about {topic} "
        f"in the {niche} niche. {tone} lighting, clean composition, space on the "
        "left for large text, no words in the image."
    )
    return ThumbnailBrief(text=short, image_prompt=image_prompt)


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


def _gradient_background() -> Image.Image:
    base = Image.new("RGB", (WIDTH, HEIGHT), (15, 23, 42))
    top = (30, 58, 138)
    bottom = (2, 6, 23)
    for y in range(HEIGHT):
        ratio = y / HEIGHT
        color = tuple(int(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        ImageDraw.Draw(base).line([(0, y), (WIDTH, y)], fill=color)
    return base


def render_thumbnail(
    text: str,
    out_path: str | Path,
    background: str | Path | None = None,
) -> Path:
    if background and Path(background).exists():
        img = Image.open(background).convert("RGB").resize((WIDTH, HEIGHT))
    else:
        img = _gradient_background()
    draw = ImageDraw.Draw(img)
    font = _load_font(140)
    margin = 70
    max_width = WIDTH - 2 * margin

    lines = []
    for candidate in textwrap.wrap(text, width=12) or [text]:
        while draw.textlength(candidate, font=font) > max_width and " " in candidate:
            candidate = candidate.rsplit(" ", 1)[0]
        lines.append(candidate)

    total_height = len(lines) * 150
    y = (HEIGHT - total_height) // 2
    for line in lines:
        for dx, dy in ((-4, -4), (4, 4), (-4, 4), (4, -4)):
            draw.text((margin + dx, y + dy), line, font=font, fill=(2, 6, 23))
        draw.text((margin, y), line, font=font, fill=(250, 204, 21))
        y += 150

    out = Path(out_path)
    img.save(out)
    return out


def generate_ai_background(
    image_prompt: str,
    out_path: str | Path,
    api_key: str | None = None,
    model: str = "gpt-image-1",
    timeout: int = 120,
) -> Path:
    """Generate a background image via the OpenAI images API.

    Requires OPENAI_API_KEY. Not used in tests.
    """
    api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "prompt": image_prompt, "size": "1536x1024", "n": 1}
    resp = requests.post(OPENAI_IMAGE_URL, headers=headers, json=payload, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    b64 = data["data"][0]["b64_json"]
    out = Path(out_path)
    out.write_bytes(base64.b64decode(b64))
    return out


def build_thumbnail(
    topic: str,
    out_dir: str | Path,
    niche: str = "general",
    tone: str = "bold",
    use_ai_background: bool = False,
) -> tuple[ThumbnailBrief, Path]:
    out_dir = ensure_dir(out_dir)
    brief = build_brief(topic, niche, tone)
    background = None
    if use_ai_background:
        background = generate_ai_background(brief.image_prompt, out_dir / "thumb_bg.png")
    path = render_thumbnail(brief.text, out_dir / "thumbnail.png", background)
    return brief, path
