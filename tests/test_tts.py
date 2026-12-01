import pytest

from yt_autopilot.tts import get_tts
from yt_autopilot.tts.base import TTSError
from yt_autopilot.video import _probe_duration


def test_offline_tts_creates_timed_wav(tmp_path):
    tts = get_tts("offline", prefer_engine=False)
    out = tts.synthesize("word " * 150, tmp_path / "a.wav")
    assert out.exists()
    duration = _probe_duration(out)
    assert duration is not None
    assert 45 < duration < 75


def test_unknown_tts_raises():
    with pytest.raises(TTSError):
        get_tts("nope")


def test_elevenlabs_requires_key(monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    with pytest.raises(TTSError):
        get_tts("elevenlabs")
