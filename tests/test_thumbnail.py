import base64

from PIL import Image

from yt_autopilot import thumbnail as thumb


def test_build_brief_shortens_and_prompts():
    brief = thumb.build_brief("How DNS Works In Detail Today", niche="net")
    assert brief.text == "HOW DNS WORKS IN"
    assert "no words in the image" in brief.image_prompt


def test_render_thumbnail_dimensions(tmp_path):
    out = thumb.render_thumbnail("BIG TEXT", tmp_path / "t.png")
    with Image.open(out) as img:
        assert img.size == (1280, 720)


def test_build_thumbnail_offline(tmp_path):
    brief, path = thumb.build_thumbnail("A Topic", tmp_path)
    assert path.exists()
    assert brief.text


def test_generate_ai_background_mocked(tmp_path, monkeypatch):
    png = Image.new("RGB", (16, 16), (1, 2, 3))
    buf = tmp_path / "x.png"
    png.save(buf)
    b64 = base64.b64encode(buf.read_bytes()).decode()

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"data": [{"b64_json": b64}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        return FakeResp()

    monkeypatch.setattr(thumb.requests, "post", fake_post)
    out = thumb.generate_ai_background("prompt", tmp_path / "bg.png", api_key="sk-test")
    assert out.exists()
