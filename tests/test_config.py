import pytest

from yt_autopilot.config import load_config


def test_load_config_defaults(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("topic: My Topic\n", encoding="utf-8")
    config = load_config(cfg)
    assert config.topic == "My Topic"
    assert config.tts.provider == "offline"
    assert config.youtube.publish is False


def test_load_config_overrides_and_ignores_unknown(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text(
        "topic: T\nscript:\n  body_points: 6\n  bogus: 1\nyoutube:\n  privacy_status: unlisted\n",
        encoding="utf-8",
    )
    config = load_config(cfg)
    assert config.script.body_points == 6
    assert config.youtube.privacy_status == "unlisted"


def test_missing_topic_raises(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("output_dir: x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(cfg)
