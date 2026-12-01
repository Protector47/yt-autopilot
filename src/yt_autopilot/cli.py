"""Command line interface for yt-autopilot."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from yt_autopilot import __version__
from yt_autopilot.config import load_config
from yt_autopilot.llm import get_provider
from yt_autopilot.pipeline import Pipeline, _script_from_dict
from yt_autopilot.script import ScriptWriter
from yt_autopilot.seo import SeoWriter, chapters_from_sections
from yt_autopilot.thumbnail import build_thumbnail
from yt_autopilot.tts import get_tts
from yt_autopilot.utils import ensure_dir, read_json, write_json
from yt_autopilot.video import VideoAssembler
from yt_autopilot.youtube import YouTubeUploader


def _print(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _cmd_script(args) -> int:
    provider = get_provider(args.llm, model=args.model) if args.model else get_provider(args.llm)
    writer = ScriptWriter(provider)
    script = writer.write(
        args.topic,
        niche=args.niche,
        audience=args.audience,
        tone=args.tone,
        target_seconds=args.target_seconds,
        body_points=args.body_points,
        hook_count=args.hook_count,
    )
    if args.out:
        write_json(args.out, script.to_dict())
    _print(script.to_dict())
    return 0


def _cmd_seo(args) -> int:
    provider = get_provider(args.llm)
    chapters = None
    if args.script and Path(args.script).exists():
        script = _script_from_dict(read_json(args.script))
        chapters = chapters_from_sections(script.sections)
    seo = SeoWriter(provider).write(
        args.topic,
        niche=args.niche,
        audience=args.audience,
        chapters=chapters,
        extra_keywords=args.tag or [],
    )
    data = seo.to_dict()
    data["description_with_chapters"] = seo.description_with_chapters()
    if args.out:
        write_json(args.out, data)
    _print(data)
    return 0


def _cmd_thumbnail(args) -> int:
    brief, path = build_thumbnail(
        args.topic,
        args.out_dir,
        niche=args.niche,
        tone=args.tone,
        use_ai_background=args.ai_background,
    )
    _print({"brief": brief.to_dict(), "image": str(path)})
    return 0


def _cmd_video(args) -> int:
    ensure_dir(args.out_dir)
    if args.script:
        script = _script_from_dict(read_json(args.script))
    else:
        script = ScriptWriter(get_provider(args.llm)).write(args.topic, niche=args.niche)
        write_json(Path(args.out_dir) / "script.json", script.to_dict())
    assembler = VideoAssembler(get_tts(args.tts, **({"voice": args.voice} if args.voice else {})))
    result = assembler.assemble(
        script.sections,
        args.out_dir,
        name=args.name,
        burn_subtitles=args.burn_subtitles,
        fps=args.fps,
    )
    _print(
        {
            "video": str(result.video_path),
            "audio": str(result.audio_path),
            "srt": str(result.srt_path),
            "duration_seconds": result.duration_seconds,
        }
    )
    return 0


def _cmd_upload(args) -> int:
    dry_run = not args.publish
    service = None
    if not dry_run:
        from yt_autopilot.youtube import build_service, get_credentials

        creds = get_credentials(args.client_secret, args.token)
        service = build_service(creds)
    uploader = YouTubeUploader(service=service, dry_run=dry_run)
    result = uploader.upload(
        args.video,
        title=args.title,
        description=args.description,
        tags=args.tag or [],
        category_id=args.category,
        privacy_status=args.privacy,
        publish_at=args.publish_at,
        thumbnail=args.thumbnail,
    )
    _print(result)
    return 0


def _cmd_pipeline(args) -> int:
    config = load_config(args.config)
    if args.output_dir:
        config.output_dir = args.output_dir
    if args.publish:
        config.youtube.publish = True
    pipeline = Pipeline(config)
    result = pipeline.run(force=args.force, until=args.until)
    _print(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yt-autopilot",
        description="Open source YouTube automation toolkit (bring your own keys).",
    )
    parser.add_argument("--version", action="version", version=f"yt-autopilot {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("script", help="Write hooks, outline, and a full script.")
    p.add_argument("--topic", required=True)
    p.add_argument("--niche", default="general")
    p.add_argument("--audience", default="beginner")
    p.add_argument("--tone", default="clear and direct")
    p.add_argument("--target-seconds", type=int, default=240)
    p.add_argument("--body-points", type=int, default=4)
    p.add_argument("--hook-count", type=int, default=5)
    p.add_argument("--llm", default="auto")
    p.add_argument("--model", default=None)
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_script)

    p = sub.add_parser("seo", help="Generate titles, description, tags, chapters, hashtags.")
    p.add_argument("--topic", required=True)
    p.add_argument("--niche", default="general")
    p.add_argument("--audience", default="beginner")
    p.add_argument("--script", default=None, help="script.json to derive chapters from")
    p.add_argument("--tag", action="append", help="extra keyword, repeatable")
    p.add_argument("--llm", default="auto")
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_seo)

    p = sub.add_parser("thumbnail", help="Build thumbnail text, prompt, and a rendered image.")
    p.add_argument("--topic", required=True)
    p.add_argument("--niche", default="general")
    p.add_argument("--tone", default="bold")
    p.add_argument("--ai-background", action="store_true", help="generate a background via OpenAI")
    p.add_argument("--out-dir", default="outputs")
    p.set_defaults(func=_cmd_thumbnail)

    p = sub.add_parser("video", help="Assemble narration and slides into an MP4 with subtitles.")
    p.add_argument("--script", default=None, help="script.json produced by the script command")
    p.add_argument("--topic", default=None, help="topic to draft a script if none is given")
    p.add_argument("--niche", default="general")
    p.add_argument("--llm", default="offline")
    p.add_argument("--tts", default="offline")
    p.add_argument("--voice", default=None)
    p.add_argument("--name", default="video")
    p.add_argument("--fps", type=int, default=25)
    p.add_argument("--burn-subtitles", action="store_true")
    p.add_argument("--out-dir", default="outputs")
    p.set_defaults(func=_cmd_video)

    p = sub.add_parser("upload", help="Upload to YouTube (dry run unless --publish).")
    p.add_argument("--video", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--tag", action="append")
    p.add_argument("--category", default="27")
    p.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    p.add_argument("--publish-at", default=None, help="RFC 3339 time; requires privacy=private")
    p.add_argument("--thumbnail", default=None)
    p.add_argument("--client-secret", default="client_secret.json")
    p.add_argument("--token", default="token.json")
    p.add_argument("--publish", action="store_true", help="actually upload; off by default")
    p.set_defaults(func=_cmd_upload)

    p = sub.add_parser("pipeline", help="Run every stage from a YAML config.")
    p.add_argument("--config", required=True)
    p.add_argument("--output-dir", default=None)
    p.add_argument(
        "--until",
        default=None,
        choices=["script", "seo", "thumbnail", "video", "upload"],
    )
    p.add_argument("--force", action="store_true", help="rerun stages even if finished")
    p.add_argument("--publish", action="store_true", help="override config to publish")
    p.set_defaults(func=_cmd_pipeline)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
