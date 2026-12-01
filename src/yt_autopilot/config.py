"""Pipeline configuration loaded from YAML."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml


@dataclass
class ScriptConfig:
    niche: str = "general"
    audience: str = "beginner"
    tone: str = "clear and direct"
    target_seconds: int = 240
    body_points: int = 4
    hook_count: int = 5


@dataclass
class LLMConfig:
    provider: str = "auto"
    model: str | None = None


@dataclass
class TTSConfig:
    provider: str = "offline"
    voice: str | None = None


@dataclass
class ThumbnailConfig:
    tone: str = "bold"
    use_ai_background: bool = False


@dataclass
class VideoRenderConfig:
    width: int = 1280
    height: int = 720
    fps: int = 25
    burn_subtitles: bool = False


@dataclass
class YouTubeConfig:
    category_id: str = "27"
    privacy_status: str = "private"
    publish_at: str | None = None
    extra_tags: list[str] = field(default_factory=list)
    client_secret: str = "client_secret.json"
    token_path: str = "token.json"
    publish: bool = False


@dataclass
class PipelineConfig:
    topic: str
    output_dir: str = "outputs"
    script: ScriptConfig = field(default_factory=ScriptConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    thumbnail: ThumbnailConfig = field(default_factory=ThumbnailConfig)
    video: VideoRenderConfig = field(default_factory=VideoRenderConfig)
    youtube: YouTubeConfig = field(default_factory=YouTubeConfig)

    def to_dict(self) -> dict:
        return asdict(self)


def _section(cls, data: dict | None):
    data = data or {}
    allowed = {f for f in cls.__dataclass_fields__}
    filtered = {k: v for k, v in data.items() if k in allowed}
    return cls(**filtered)


def load_config(path: str | Path) -> PipelineConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if "topic" not in raw:
        raise ValueError("config must define 'topic'")
    return PipelineConfig(
        topic=str(raw["topic"]),
        output_dir=str(raw.get("output_dir", "outputs")),
        script=_section(ScriptConfig, raw.get("script")),
        llm=_section(LLMConfig, raw.get("llm")),
        tts=_section(TTSConfig, raw.get("tts")),
        thumbnail=_section(ThumbnailConfig, raw.get("thumbnail")),
        video=_section(VideoRenderConfig, raw.get("video")),
        youtube=_section(YouTubeConfig, raw.get("youtube")),
    )
