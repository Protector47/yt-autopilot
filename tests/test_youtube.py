import pytest

from yt_autopilot.youtube import (
    YouTubeError,
    YouTubeUploader,
    build_request_body,
    normalize_publish_at,
)


def test_normalize_publish_at_formats_utc():
    assert normalize_publish_at("2026-12-25T10:00:00Z") == "2026-12-25T10:00:00Z"
    assert normalize_publish_at(None) is None
    out = normalize_publish_at("2026-12-25T10:00:00+05:00")
    assert out == "2026-12-25T05:00:00Z"


def test_schedule_requires_private():
    with pytest.raises(YouTubeError):
        build_request_body("t", "d", [], "27", "public", "2026-12-25T10:00:00Z")
    body = build_request_body("t", "d", ["a"], "27", "private", "2026-12-25T10:00:00Z")
    assert body["status"]["publishAt"] == "2026-12-25T10:00:00Z"


def test_invalid_privacy_rejected():
    with pytest.raises(YouTubeError):
        build_request_body("t", "d", [], "27", "weird", None)


def test_dry_run_returns_plan(tmp_path):
    uploader = YouTubeUploader(dry_run=True)
    result = uploader.upload(
        tmp_path / "missing.mp4",
        title="My Title",
        description="desc",
        tags=["a", "b"],
        privacy_status="private",
    )
    assert result["dry_run"] is True
    assert result["request_body"]["snippet"]["title"] == "My Title"


def test_publish_with_fake_service(tmp_path):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"fake")
    thumbnail = tmp_path / "t.png"
    thumbnail.write_bytes(b"png")

    calls = {"insert": 0, "thumb": 0}

    class FakeRequest:
        def next_chunk(self):
            return None, {"id": "abc123"}

    class FakeVideos:
        def insert(self, part, body, media_body):
            calls["insert"] += 1
            return FakeRequest()

    class FakeThumbSet:
        def execute(self):
            calls["thumb"] += 1

    class FakeThumbnails:
        def set(self, videoId, media_body):
            return FakeThumbSet()

    class FakeService:
        def videos(self):
            return FakeVideos()

        def thumbnails(self):
            return FakeThumbnails()

    import yt_autopilot.youtube as yt

    class FakeMedia:
        def __init__(self, *a, **k):
            pass

    import sys
    import types

    fake_http = types.ModuleType("googleapiclient.http")
    fake_http.MediaFileUpload = FakeMedia
    fake_pkg = types.ModuleType("googleapiclient")
    sys.modules.setdefault("googleapiclient", fake_pkg)
    sys.modules["googleapiclient.http"] = fake_http

    uploader = yt.YouTubeUploader(service=FakeService(), dry_run=False)
    result = uploader.upload(
        video,
        title="t",
        description="d",
        tags=["a"],
        thumbnail=thumbnail,
    )
    assert result["video_id"] == "abc123"
    assert result["url"] == "https://youtu.be/abc123"
    assert calls == {"insert": 1, "thumb": 1}
