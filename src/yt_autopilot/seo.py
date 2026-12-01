"""SEO metadata: titles, description, tags, chapters, hashtags."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from yt_autopilot.llm import LLMProvider, get_provider
from yt_autopilot.utils import extract_json

MAX_TITLE_LEN = 100
MAX_DESCRIPTION_LEN = 5000
MAX_TAGS_TOTAL_CHARS = 500

TITLE_TEMPLATES = [
    "{topic}: A Clear Guide For {audience_title}",
    "{topic} Explained In Plain Language",
    "How {topic} Really Works (And How To Use It)",
    "The {topic} Basics Everyone Should Know",
    "{topic}: What To Do First",
]


@dataclass
class Chapter:
    start_seconds: float
    title: str

    @property
    def timestamp(self) -> str:
        total = int(round(self.start_seconds))
        minutes, seconds = divmod(total, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:d}:{seconds:02d}"


@dataclass
class SeoResult:
    title: str
    titles: list[str]
    description: str
    tags: list[str]
    hashtags: list[str]
    chapters: list[Chapter] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def description_with_chapters(self) -> str:
        if not self.chapters:
            return self.description
        lines = [self.description, "", "Chapters"]
        for chapter in self.chapters:
            lines.append(f"{chapter.timestamp} {chapter.title}")
        return "\n".join(lines)


def _keywords(topic: str, niche: str, extra: list[str] | None) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9]+", f"{topic} {niche}".lower())
    seen: list[str] = []
    for word in [*words, *(extra or [])]:
        word = word.strip().lower()
        if word and word not in seen:
            seen.append(word)
    return seen


class SeoWriter:
    def __init__(self, provider: LLMProvider | None = None):
        self.provider = provider or get_provider("offline")

    def _deterministic(
        self,
        topic: str,
        niche: str,
        audience: str,
        chapters: list[Chapter],
        extra_keywords: list[str] | None,
    ) -> SeoResult:
        audience_title = audience.title()
        titles = []
        for template in TITLE_TEMPLATES:
            title = template.format(topic=topic, audience_title=audience_title)
            titles.append(title[:MAX_TITLE_LEN])
        keywords = _keywords(topic, niche, extra_keywords)
        description = (
            f"{topic} explained for {audience} viewers.\n\n"
            f"This video breaks {topic} into simple steps you can follow today. "
            f"We cover what it is, why it matters, and the common mistake to avoid.\n\n"
            f"Topics: {', '.join(keywords[:8])}."
        )[:MAX_DESCRIPTION_LEN]
        tags = self._cap_tags(keywords + [topic.lower(), niche.lower(), "tutorial", "guide"])
        hashtags = [f"#{re.sub(r'[^a-z0-9]', '', k)}" for k in keywords[:3] if k]
        return SeoResult(
            title=titles[0],
            titles=titles,
            description=description,
            tags=tags,
            hashtags=hashtags,
            chapters=chapters,
        )

    @staticmethod
    def _cap_tags(tags: list[str]) -> list[str]:
        result: list[str] = []
        total = 0
        for tag in tags:
            tag = tag.strip().lower()
            if not tag or tag in result:
                continue
            if total + len(tag) > MAX_TAGS_TOTAL_CHARS:
                break
            result.append(tag)
            total += len(tag)
        return result

    def write(
        self,
        topic: str,
        *,
        niche: str = "general",
        audience: str = "beginner",
        chapters: list[Chapter] | None = None,
        extra_keywords: list[str] | None = None,
    ) -> SeoResult:
        chapters = chapters or []
        draft = self._deterministic(topic, niche, audience, chapters, extra_keywords)
        if self.provider.is_offline:
            return draft
        try:
            return self._refine(draft, topic, audience)
        except Exception:
            return draft

    def _refine(self, draft: SeoResult, topic: str, audience: str) -> SeoResult:
        system = (
            "You are a YouTube SEO specialist. Return strict JSON only. Do not use "
            "em dashes or en dashes. Keep titles under 100 characters."
        )
        prompt = (
            f"Improve the YouTube metadata for a video about {topic} for {audience} "
            "viewers. Return JSON with keys title, titles, description, tags, "
            "hashtags. Keep tags lowercase.\n\n"
            f"Current: {draft.to_dict()}"
        )
        raw = self.provider.complete(prompt, system=system, max_tokens=1500)
        if not raw.strip():
            return draft
        data = extract_json(raw)
        if not isinstance(data, dict):
            return draft
        draft.title = str(data.get("title", draft.title))[:MAX_TITLE_LEN]
        if isinstance(data.get("titles"), list):
            draft.titles = [str(t)[:MAX_TITLE_LEN] for t in data["titles"]]
        draft.description = str(data.get("description", draft.description))[:MAX_DESCRIPTION_LEN]
        if isinstance(data.get("tags"), list):
            draft.tags = self._cap_tags([str(t) for t in data["tags"]])
        if isinstance(data.get("hashtags"), list):
            draft.hashtags = [str(h) for h in data["hashtags"]]
        return draft


def chapters_from_sections(sections) -> list[Chapter]:
    """Build chapters from script sections using cumulative narration time."""
    chapters: list[Chapter] = []
    start = 0.0
    for section in sections:
        chapters.append(Chapter(start_seconds=round(start, 2), title=section.heading))
        start += section.seconds
    return chapters
