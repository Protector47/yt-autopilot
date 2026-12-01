"""End to end pipeline with resumable stages and one folder per video.

Stages run in order: script, seo, thumbnail, video, upload. Each stage writes
its output into the video folder and records completion in state.json. Rerunning
skips finished stages unless force is set, so a long run can resume after an
interruption. The upload stage defaults to a dry run and never publishes
publicly unless the config asks for it.
"""

from __future__ import annotations

from pathlib import Path

from yt_autopilot.config import PipelineConfig
from yt_autopilot.llm import get_provider
from yt_autopilot.script import Script, ScriptWriter, Section
from yt_autopilot.seo import SeoWriter, chapters_from_sections
from yt_autopilot.thumbnail import build_thumbnail
from yt_autopilot.tts import get_tts
from yt_autopilot.utils import ensure_dir, read_json, slugify, write_json, write_text
from yt_autopilot.video import VideoAssembler
from yt_autopilot.youtube import YouTubeUploader

STAGES = ("script", "seo", "thumbnail", "video", "upload")


def _script_from_dict(data: dict) -> Script:
    from yt_autopilot.script import Hook

    script = Script(
        topic=data["topic"],
        niche=data["niche"],
        audience=data["audience"],
        tone=data["tone"],
        target_seconds=data["target_seconds"],
    )
    script.hooks = [Hook(**h) for h in data.get("hooks", [])]
    script.outline = data.get("outline", [])
    script.sections = [
        Section(heading=s["heading"], beat=s["beat"], narration=s["narration"])
        for s in data.get("sections", [])
    ]
    return script


class Pipeline:
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.root = ensure_dir(Path(config.output_dir) / slugify(config.topic))
        self.state_path = self.root / "state.json"
        self.state = self._load_state()

    def _load_state(self) -> dict:
        if self.state_path.exists():
            data = read_json(self.state_path)
            if isinstance(data, dict):
                return data
        return {"stages": {}}

    def _save_state(self) -> None:
        write_json(self.state_path, self.state)

    def _done(self, stage: str) -> bool:
        return bool(self.state.get("stages", {}).get(stage))

    def _mark(self, stage: str) -> None:
        self.state.setdefault("stages", {})[stage] = True
        self._save_state()

    def run(self, *, force: bool = False, until: str | None = None) -> dict:
        order = STAGES
        if until:
            if until not in STAGES:
                raise ValueError(f"unknown stage '{until}'")
            order = STAGES[: STAGES.index(until) + 1]
        for stage in order:
            if self._done(stage) and not force:
                continue
            getattr(self, f"_stage_{stage}")()
            self._mark(stage)
        return {"output_dir": str(self.root), "state": self.state}

    def _make_llm(self):
        name = self.config.llm.provider
        model = self.config.llm.model
        if model and name not in ("offline", "auto"):
            return get_provider(name, model=model)
        return get_provider(name)

    def _stage_script(self) -> Script:
        provider = self._make_llm()
        writer = ScriptWriter(provider)
        sc = self.config.script
        script = writer.write(
            self.config.topic,
            niche=sc.niche,
            audience=sc.audience,
            tone=sc.tone,
            target_seconds=sc.target_seconds,
            body_points=sc.body_points,
            hook_count=sc.hook_count,
        )
        write_json(self.root / "script.json", script.to_dict())
        write_text(self.root / "script.txt", script.narration)
        return script

    def _load_script(self) -> Script:
        return _script_from_dict(read_json(self.root / "script.json"))

    def _stage_seo(self) -> None:
        script = self._load_script()
        provider = self._make_llm()
        chapters = chapters_from_sections(script.sections)
        seo = SeoWriter(provider).write(
            self.config.topic,
            niche=self.config.script.niche,
            audience=self.config.script.audience,
            chapters=chapters,
            extra_keywords=self.config.youtube.extra_tags,
        )
        data = seo.to_dict()
        data["description_with_chapters"] = seo.description_with_chapters()
        write_json(self.root / "seo.json", data)

    def _stage_thumbnail(self) -> None:
        brief, path = build_thumbnail(
            self.config.topic,
            self.root,
            niche=self.config.script.niche,
            tone=self.config.thumbnail.tone,
            use_ai_background=self.config.thumbnail.use_ai_background,
        )
        write_json(
            self.root / "thumbnail.json",
            {"brief": brief.to_dict(), "image": str(path)},
        )

    def _stage_video(self) -> None:
        script = self._load_script()
        tts = get_tts(self.config.tts.provider)
        assembler = VideoAssembler(
            tts, width=self.config.video.width, height=self.config.video.height
        )
        result = assembler.assemble(
            script.sections,
            self.root,
            name="video",
            burn_subtitles=self.config.video.burn_subtitles,
            fps=self.config.video.fps,
        )
        write_json(
            self.root / "video.json",
            {
                "video": str(result.video_path),
                "audio": str(result.audio_path),
                "srt": str(result.srt_path),
                "duration_seconds": result.duration_seconds,
            },
        )

    def _stage_upload(self) -> None:
        seo = read_json(self.root / "seo.json")
        video_info = read_json(self.root / "video.json")
        thumb = read_json(self.root / "thumbnail.json")
        yt = self.config.youtube
        dry_run = not yt.publish
        service = None
        if not dry_run:
            from yt_autopilot.youtube import build_service, get_credentials

            creds = get_credentials(yt.client_secret, yt.token_path)
            service = build_service(creds)
        uploader = YouTubeUploader(service=service, dry_run=dry_run)
        result = uploader.upload(
            video_info["video"],
            title=seo["title"],
            description=seo.get("description_with_chapters", seo["description"]),
            tags=seo["tags"],
            category_id=yt.category_id,
            privacy_status=yt.privacy_status,
            publish_at=yt.publish_at,
            thumbnail=thumb["image"],
        )
        write_json(self.root / "upload.json", result)
