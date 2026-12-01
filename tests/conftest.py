import json

from yt_autopilot.llm.base import LLMProvider


class FakeLLM(LLMProvider):
    """A non-offline provider that returns canned JSON for refine steps."""

    name = "fake"
    is_offline = False

    def __init__(self, payload):
        self._payload = payload

    def complete(self, prompt: str, *, system: str = "", max_tokens: int = 2000) -> str:
        return json.dumps(self._payload)
