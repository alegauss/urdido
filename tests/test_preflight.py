"""VM56: all independent declaration failures precede every render subprocess."""

from types import SimpleNamespace

import pytest

from urdido import cache
from urdido.build import Build, main
from urdido.preflight import PreflightRefused, illustrated


def test_valid_preflight_is_read_only_and_returns_production_declarations(cut):
    build = Build(cut.declaration, SimpleNamespace(language="en"))
    before = {str(p): p.read_bytes() for p in cut.folder.rglob("*") if p.is_file()}
    script, cards, story = illustrated(build)
    assert script == cut.script and cards == cut.cards and story == cut.story
    assert before == {
        str(p): p.read_bytes() for p in cut.folder.rglob("*") if p.is_file()
    }


@pytest.mark.parametrize("plan", [False, True])
def test_all_missing_anchors_and_stale_words_fail_before_render_for_plan_and_build(
    cut, plan
):
    cut.write(
        "highlights.json",
        {
            "style": {"font": "Fixture", "color": "#00ff00"},
            "lines": {
                "intro": [{"show": "missing article"}, {"show": "another typo"}],
                "unknown": [],
            },
        },
    )
    cut.write("narration/en/outro.words.json", {"sha256": "stale", "words": []})
    cut.write("translations.json", {"outro": ["Tchau"]})
    (cut.folder / "font.ttf").unlink()
    with pytest.raises(PreflightRefused) as failure:
        main([str(cut.declaration), "--language", "en", *(["--plan"] if plan else [])])
    findings = failure.value.findings
    assert len([f for f in findings if "not heard" in f["message"]]) == 2
    assert any(
        "word times of an earlier take" in f["message"] and f["take"] == "outro"
        for f in findings
    )
    stale = next(f["message"] for f in findings if "earlier take" in f["message"])
    assert f"urdido words {cut.declaration} --language en" in stale
    assert any("missing take translation" in f["message"] for f in findings)
    assert any(f["field"] == "theme.fonts" for f in findings)
    assert any("unknown narration take" in f["message"] for f in findings)
    assert all(set(f) == {"file", "field", "take", "beat", "message"} for f in findings)
    assert not (cut.folder / "video/parts/illustrated").exists()


def test_source_bounds_beat_anchors_and_translation_mismatch_are_collected(cut):
    (cut.folder / "clip.mp4").write_bytes(b"probed by fixture")
    cut.story["media"] = {
        "clip": {
            "file": "clip.mp4",
            "license": "Own",
            "author": "Fixture",
            "url": "https://example.org",
        }
    }
    cut.story["scenes"]["intro"] = [
        {
            "id": "short-shot",
            "title": "Clip",
            "source": "own",
            "asset": "clip",
            "layout": "footage",
            "at": 2,
        }
    ]
    cut.story["scenes"]["outro"] = [
        {"id": "before", "title": "A", "source": "missing"},
        {"id": "anchored", "title": "B", "source": "own", "from_word": "unheard"},
    ]
    cut.write("story.json", cut.story)
    cut.write("translations.json", {"intro": [], "outro": ["Tchau"]})
    with pytest.raises(PreflightRefused) as failure:
        illustrated(Build(cut.declaration, SimpleNamespace(language="en")))
    findings = failure.value.findings
    assert any(
        "shorter" in f["message"] and f["beat"] == "short-shot" for f in findings
    )
    assert any(
        "unknown source" in f["message"] and f["beat"] == "before" for f in findings
    )
    assert any(
        f["field"].endswith("from_word") and f["beat"] == "anchored" for f in findings
    )
    assert any("translated sentences" in f["message"] for f in findings)


def test_unordered_word_times_cannot_reach_anchor_resolution(cut):
    file = cut.folder / "narration/en/intro.mp3"
    cut.write(
        "narration/en/intro.words.json",
        {
            "sha256": cache.file_hash(file),
            "words": [
                {"text": "Hello", "start": 1, "end": 2},
                {"text": "again", "start": 0, "end": 1},
            ],
        },
    )
    with pytest.raises(PreflightRefused, match="unordered word times"):
        illustrated(Build(cut.declaration, SimpleNamespace(language="en")))


def test_editorial_label_conflict_fails_before_render(cut):
    cut.story["scenes"]["intro"][0]["caption"] = "A competing label"
    cut.write("story.json", cut.story)
    with pytest.raises(PreflightRefused, match="label conflicts"):
        main([str(cut.declaration), "--language", "en"])
