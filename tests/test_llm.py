import pytest

from yt_autopilot.llm import get_provider
from yt_autopilot.llm.base import LLMError
from yt_autopilot.llm.offline import OfflineProvider


def test_offline_provider_returns_empty():
    p = get_provider("offline")
    assert isinstance(p, OfflineProvider)
    assert p.is_offline is True
    assert p.complete("anything") == ""


def test_auto_falls_back_to_offline(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    p = get_provider("auto")
    assert p.is_offline is True


def test_auto_picks_openai_when_key_present(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    p = get_provider("auto")
    assert p.name == "openai"


def test_unknown_provider_raises():
    with pytest.raises(LLMError):
        get_provider("does-not-exist")


def test_anthropic_requires_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(LLMError):
        get_provider("anthropic")
