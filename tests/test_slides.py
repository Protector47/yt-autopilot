from PIL import Image

from yt_autopilot.script import ScriptWriter
from yt_autopilot.slides import render_slide, render_slides


def test_render_slide_dimensions(tmp_path):
    out = render_slide("Heading", "Some body text that wraps nicely.", tmp_path / "s.png")
    with Image.open(out) as img:
        assert img.size == (1280, 720)


def test_render_slides_one_per_section(tmp_path):
    script = ScriptWriter().write("Topic", body_points=3)
    paths = render_slides(script.sections, tmp_path / "slides")
    assert len(paths) == len(script.sections)
    assert all(p.exists() for p in paths)
