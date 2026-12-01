import pytest

from yt_autopilot.config import PipelineConfig, ScriptConfig
from yt_autopilot.pipeline import Pipeline
from yt_autopilot.utils import ffmpeg_available, read_json

pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")


def _config(tmp_path):
    return PipelineConfig(
        topic="How TLS Works",
        output_dir=str(tmp_path / "outs"),
        script=ScriptConfig(niche="security", body_points=2),
    )


def test_pipeline_runs_all_stages(tmp_path):
    pipeline = Pipeline(_config(tmp_path))
    result = pipeline.run()
    stages = result["state"]["stages"]
    assert all(stages[s] for s in ("script", "seo", "thumbnail", "video", "upload"))
    root = pipeline.root
    assert (root / "video.mp4").exists()
    upload = read_json(root / "upload.json")
    assert upload["dry_run"] is True


def test_pipeline_resumes_and_skips(tmp_path):
    pipeline = Pipeline(_config(tmp_path))
    pipeline.run(until="script")
    mtime = (pipeline.root / "script.json").stat().st_mtime_ns
    pipeline2 = Pipeline(_config(tmp_path))
    pipeline2.run(until="script")
    assert (pipeline2.root / "script.json").stat().st_mtime_ns == mtime


def test_pipeline_until_stops_early(tmp_path):
    pipeline = Pipeline(_config(tmp_path))
    pipeline.run(until="seo")
    assert (pipeline.root / "seo.json").exists()
    assert not (pipeline.root / "video.mp4").exists()
