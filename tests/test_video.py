import pytest

from yt_autopilot.script import ScriptWriter
from yt_autopilot.tts import get_tts
from yt_autopilot.utils import ffmpeg_available
from yt_autopilot.video import VideoAssembler, _probe_duration

pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")


def test_assemble_produces_playable_mp4(tmp_path):
    script = ScriptWriter().write("How DNS Works", niche="networking", body_points=2)
    assembler = VideoAssembler(get_tts("offline", prefer_engine=False))
    result = assembler.assemble(script.sections, tmp_path, name="demo")
    assert result.video_path.exists()
    assert result.video_path.stat().st_size > 0
    assert result.srt_path.exists()
    assert result.audio_path.exists()
    duration = _probe_duration(result.video_path)
    assert duration is not None and duration > 1.0
    assert len(result.slide_paths) == len(script.sections)


def test_assemble_with_burned_subtitles(tmp_path):
    script = ScriptWriter().write("Topic", body_points=1, hook_count=1)
    assembler = VideoAssembler(get_tts("offline", prefer_engine=False))
    result = assembler.assemble(script.sections, tmp_path, name="burned", burn_subtitles=True)
    assert result.video_path.exists()
    assert _probe_duration(result.video_path) > 0
