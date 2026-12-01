from conftest import FakeLLM
from yt_autopilot.script import HOOK_STRATEGIES, ScriptWriter


def test_offline_script_structure():
    writer = ScriptWriter()
    script = writer.write("How DNS Works", niche="networking", body_points=3, hook_count=4)
    assert len(script.hooks) == 4
    for hook in script.hooks:
        assert hook.strategy in HOOK_STRATEGIES
        assert "DNS" in hook.text or "dns" in hook.text.lower()
    assert script.outline[0] == "Hook and promise"
    assert script.outline[-1] == "Call to action"
    assert script.sections[0].beat == "cold_open"
    assert script.sections[-1].beat == "cta"
    assert script.estimated_seconds > 0
    assert "DNS" in script.narration


def test_body_points_control_section_count():
    writer = ScriptWriter()
    few = writer.write("Topic", body_points=2)
    more = writer.write("Topic", body_points=5)
    assert len(more.sections) > len(few.sections)


def test_refine_uses_llm_when_not_offline():
    payload = {
        "sections": [
            {"heading": "Hook", "beat": "cold_open", "narration": "Rewritten hook line."}
        ]
    }
    writer = ScriptWriter(FakeLLM(payload))
    script = writer.write("Topic", body_points=1, hook_count=1)
    assert script.sections[0].narration == "Rewritten hook line."


def test_refine_falls_back_on_bad_json():
    class BadLLM(FakeLLM):
        def complete(self, prompt, *, system="", max_tokens=2000):
            return "not json at all"

    writer = ScriptWriter(BadLLM({}))
    script = writer.write("Topic", body_points=2)
    assert script.sections
