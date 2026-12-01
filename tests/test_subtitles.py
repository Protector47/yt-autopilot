import re

from yt_autopilot.script import ScriptWriter
from yt_autopilot.subtitles import build_cues, render_srt


def test_srt_blocks_and_timing():
    script = ScriptWriter().write("Topic", body_points=2)
    srt = render_srt(script.sections)
    assert "-->" in srt
    first = srt.strip().splitlines()
    assert first[0] == "1"
    assert re.match(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", first[1])


def test_cues_are_monotonic():
    script = ScriptWriter().write("Topic", body_points=3)
    cues = build_cues(script.sections)
    assert cues
    for a, b in zip(cues, cues[1:], strict=False):
        assert b.start >= a.start
        assert a.end > a.start


def test_empty_sections_produce_empty_srt():
    assert render_srt([]) == ""
