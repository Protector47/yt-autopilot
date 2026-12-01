"""Hook, outline, and full script generation.

The deterministic core always produces a complete, usable script with no
network access. When an LLM provider is supplied and it is not the offline
provider, the draft is sent to the model for a natural rewrite; any failure
falls back to the deterministic draft so the pipeline never breaks.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from yt_autopilot.llm import LLMProvider, get_provider
from yt_autopilot.utils import estimate_seconds, extract_json

HOOK_STRATEGIES: dict[str, str] = {
    "curiosity_gap": "Open a loop the viewer needs closed.",
    "bold_claim": "State a strong, specific claim up front.",
    "problem_pain": "Name the exact pain the viewer feels.",
    "direct_question": "Ask a question the viewer answers in their head.",
    "pattern_interrupt": "Say something unexpected to stop the scroll.",
    "stat_shock": "Lead with a number that reframes the topic.",
    "contrarian": "Challenge the common advice on the topic.",
    "outcome_promise": "Promise a concrete result by the end.",
}

HOOK_TEMPLATES: dict[str, str] = {
    "curiosity_gap": "Most people get {topic} wrong, and the reason is not what you think.",
    "bold_claim": "You can understand {topic} in the next few minutes, even from zero.",
    "problem_pain": "If {topic} has ever left you stuck, this video is the fix.",
    "direct_question": "What if everything you were told about {topic} was only half true?",
    "pattern_interrupt": "Stop. Before you touch {topic} again, watch this first.",
    "stat_shock": "Nine out of ten people miss one step in {topic}, and it costs them.",
    "contrarian": "The usual advice on {topic} is backwards, and here is the proof.",
    "outcome_promise": "By the end of this video you will be able to do {topic} on your own.",
}

RETENTION_BEATS: dict[str, str] = {
    "cold_open": "Deliver the hook in the first five seconds with no intro.",
    "promise": "State what the viewer will walk away with.",
    "open_loop": "Tease a payoff that lands later in the video.",
    "proof": "Back the promise with a quick example or number.",
    "re_hook": "Re-hook before attention dips, roughly every forty seconds.",
    "payoff": "Close the loop you opened earlier.",
    "cta": "Give one clear call to action, not three.",
}


@dataclass
class Hook:
    strategy: str
    text: str
    rationale: str


@dataclass
class Section:
    heading: str
    beat: str
    narration: str

    @property
    def seconds(self) -> float:
        return estimate_seconds(self.narration)


@dataclass
class Script:
    topic: str
    niche: str
    audience: str
    tone: str
    target_seconds: int
    hooks: list[Hook] = field(default_factory=list)
    outline: list[str] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)

    @property
    def narration(self) -> str:
        return "\n\n".join(s.narration for s in self.sections)

    @property
    def estimated_seconds(self) -> float:
        return round(sum(s.seconds for s in self.sections), 2)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["estimated_seconds"] = self.estimated_seconds
        return data


def _split_points(topic: str, count: int) -> list[str]:
    frames = [
        f"What {topic} actually is",
        f"Why {topic} matters right now",
        f"The core steps behind {topic}",
        f"The most common mistake with {topic}",
        f"A simple example of {topic} in practice",
        f"How to go further with {topic}",
    ]
    return frames[:count]


class ScriptWriter:
    def __init__(self, provider: LLMProvider | None = None):
        self.provider = provider or get_provider("offline")

    def build_hooks(self, topic: str, count: int = 5) -> list[Hook]:
        hooks: list[Hook] = []
        for strategy, template in HOOK_TEMPLATES.items():
            hooks.append(
                Hook(
                    strategy=strategy,
                    text=template.format(topic=topic),
                    rationale=HOOK_STRATEGIES[strategy],
                )
            )
            if len(hooks) >= count:
                break
        return hooks

    def build_outline(self, topic: str, body_points: int) -> list[str]:
        points = _split_points(topic, body_points)
        return ["Hook and promise", *points, "Recap", "Call to action"]

    def _deterministic(
        self,
        topic: str,
        niche: str,
        audience: str,
        tone: str,
        target_seconds: int,
        body_points: int,
        hook_count: int,
    ) -> Script:
        hooks = self.build_hooks(topic, hook_count)
        outline = self.build_outline(topic, body_points)
        sections: list[Section] = []
        sections.append(
            Section(
                heading="Hook",
                beat="cold_open",
                narration=hooks[0].text,
            )
        )
        sections.append(
            Section(
                heading="Promise",
                beat="promise",
                narration=(
                    f"In this video you will learn {topic} as a {audience}. "
                    f"Stay to the end and you will know exactly what to do next."
                ),
            )
        )
        points = _split_points(topic, body_points)
        for index, point in enumerate(points):
            beat = "re_hook" if index and index % 2 == 0 else "proof"
            narration = (
                f"{point}. Here is the part that matters for {niche}. "
                f"Keep it concrete: one idea, one example, one takeaway. "
                f"This is where most explanations lose people, so we slow down."
            )
            sections.append(Section(heading=point, beat=beat, narration=narration))
        sections.append(
            Section(
                heading="Payoff",
                beat="payoff",
                narration=(
                    f"That closes the loop we opened at the start. "
                    f"You now have a working mental model of {topic}."
                ),
            )
        )
        sections.append(
            Section(
                heading="Recap",
                beat="payoff",
                narration=(
                    f"Quick recap: what {topic} is, why it matters, the steps, "
                    f"and the mistake to avoid."
                ),
            )
        )
        sections.append(
            Section(
                heading="Call to action",
                beat="cta",
                narration=(
                    "If this helped, subscribe so the next one finds you. "
                    "Leave one question below and I will answer it."
                ),
            )
        )
        return Script(
            topic=topic,
            niche=niche,
            audience=audience,
            tone=tone,
            target_seconds=target_seconds,
            hooks=hooks,
            outline=outline,
            sections=sections,
        )

    def write(
        self,
        topic: str,
        *,
        niche: str = "general",
        audience: str = "beginner",
        tone: str = "clear and direct",
        target_seconds: int = 240,
        body_points: int = 4,
        hook_count: int = 5,
    ) -> Script:
        draft = self._deterministic(
            topic, niche, audience, tone, target_seconds, body_points, hook_count
        )
        if self.provider.is_offline:
            return draft
        try:
            return self._refine(draft)
        except Exception:
            return draft

    def _refine(self, draft: Script) -> Script:
        system = (
            "You are a senior YouTube scriptwriter. Rewrite the narration to be "
            "natural and tight. Keep the same sections and beats. Do not use em "
            "dashes or en dashes. Return strict JSON only."
        )
        payload = {
            "topic": draft.topic,
            "tone": draft.tone,
            "audience": draft.audience,
            "sections": [
                {"heading": s.heading, "beat": s.beat, "narration": s.narration}
                for s in draft.sections
            ],
        }
        prompt = (
            "Rewrite the narration of each section. Return JSON with the shape "
            '{"sections": [{"heading": str, "beat": str, "narration": str}]}.\n\n'
            f"Draft:\n{payload}"
        )
        raw = self.provider.complete(prompt, system=system, max_tokens=3000)
        if not raw.strip():
            return draft
        data = extract_json(raw)
        sections_data = data.get("sections") if isinstance(data, dict) else None
        if not sections_data:
            return draft
        sections = [
            Section(
                heading=str(item.get("heading", draft.sections[i].heading)),
                beat=str(item.get("beat", draft.sections[i].beat)),
                narration=str(item.get("narration", draft.sections[i].narration)),
            )
            for i, item in enumerate(sections_data)
            if i < len(draft.sections)
        ]
        if not sections:
            return draft
        draft.sections = sections
        return draft
