from conftest import FakeLLM
from yt_autopilot.script import ScriptWriter
from yt_autopilot.seo import MAX_TAGS_TOTAL_CHARS, Chapter, SeoWriter, chapters_from_sections


def test_titles_within_limit_and_tags_capped():
    seo = SeoWriter().write("A Very Long Topic About Networking Fundamentals", niche="net")
    assert all(len(t) <= 100 for t in seo.titles)
    assert seo.title == seo.titles[0]
    assert sum(len(t) for t in seo.tags) <= MAX_TAGS_TOTAL_CHARS
    assert all(t == t.lower() for t in seo.tags)


def test_chapter_timestamp_format():
    assert Chapter(0, "a").timestamp == "0:00"
    assert Chapter(75, "b").timestamp == "1:15"
    assert Chapter(3661, "c").timestamp == "1:01:01"


def test_chapters_from_sections_increase():
    script = ScriptWriter().write("Topic", body_points=3)
    chapters = chapters_from_sections(script.sections)
    starts = [c.start_seconds for c in chapters]
    assert starts == sorted(starts)
    assert chapters[0].start_seconds == 0.0


def test_description_with_chapters_contains_timestamps():
    script = ScriptWriter().write("Topic", body_points=2)
    chapters = chapters_from_sections(script.sections)
    seo = SeoWriter().write("Topic", chapters=chapters)
    text = seo.description_with_chapters()
    assert "Chapters" in text
    assert "0:00" in text


def test_seo_refine_with_llm():
    payload = {
        "title": "Better Title",
        "titles": ["Better Title"],
        "description": "Better description.",
        "tags": ["one", "two"],
        "hashtags": ["#one"],
    }
    seo = SeoWriter(FakeLLM(payload)).write("Topic")
    assert seo.title == "Better Title"
    assert "one" in seo.tags
