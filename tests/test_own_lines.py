"""UR121: a script names its own lines, and a voice-only declaration has no [source]."""

import json

import pytest

from test_preflight import cut  # noqa: F401  (the preflight fixture)
from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import captions, opening
from urdido.declaration import check_side_files
from urdido.narration import Takes

PROGRAM = {
    "voice": "test",
    "model": "test",
    "lines": {
        "opening": {"en": "Good evening."},
        "pitch-1-1": {"en": "A ball, low."},
        "close": {"en": "Good night."},
    },
}

VOICE_ONLY = """[video]
name = "program"
languages = { en = "eng" }
[narration]
script = "script.json"
takes = "narration"
"""


def side(tmp_path, script, decl):
    (tmp_path / "script.json").write_text(json.dumps(script), encoding="utf-8")
    return check_side_files(
        {"narration": {"script": "script.json"}, **decl}, lambda f: tmp_path / f
    )


def test_a_script_of_its_own_lines_reads_them_in_order(tmp_path):
    takes = Takes(PROGRAM, str(tmp_path))
    assert list(takes.lines) == ["opening", "pitch-1-1", "close"]
    assert takes.text_of("pitch-1-1", "en") == "A ball, low."
    assert takes.take_file("en", "close").endswith("close.mp3")
    assert opening.check(PROGRAM, "en") == []
    assert captions.languages_of(PROGRAM) == ["en"]


def test_own_lines_follow_the_named_ones():
    script = {
        "intro": {"en": "Hi."},
        "chapters": {},
        "outro": {"en": "Bye."},
        "lines": {"sting": {"en": "Now."}},
    }
    assert list(Takes(script, ".").lines) == ["intro", "outro", "sting"]


@pytest.mark.parametrize(
    ("lines", "says"),
    [
        ({"pitch:1:2": {"en": "x"}}, "letters, digits"),
        ({"intro": {"en": "x"}}, "already reads intro"),
    ],
)
def test_a_line_name_a_file_cannot_carry_or_the_script_has_is_refused(
    tmp_path, lines, says
):
    script = {"intro": {"en": "Hi."}, "chapters": {}, "outro": {"en": "B."}}
    found = side(tmp_path, {**script, "lines": lines}, {})
    assert len(found) == 1 and says in found[0]
    with pytest.raises(ValueError):
        Takes({**script, "lines": lines}, ".")


def test_a_kind_that_reads_intro_chapters_and_outro_still_needs_them(tmp_path):
    found = side(tmp_path, PROGRAM, {"source": {"kind": "explainer"}})
    assert found == [
        f"{tmp_path / 'script.json'}: an explainer source needs the script's "
        "intro, chapters, outro"
    ]
    assert side(tmp_path, PROGRAM, {"source": {"kind": "rendered"}}) == []
    assert side(tmp_path, PROGRAM, {}) == []
    assert "has no line" in side(tmp_path, {"voice": "v"}, {})[0]


def test_a_missing_language_names_the_line(tmp_path):
    decl = {"video": {"languages": {"en": "eng", "pt": "por"}}}
    found = side(tmp_path, PROGRAM, decl)
    assert any(p.endswith("line pitch-1-1 has no pt") for p in found)


def test_prepare_plans_a_voice_only_declaration_by_its_own_names(prepared):  # noqa: F811
    video = prepared.cut
    video.script = PROGRAM
    video.write("script.json", PROGRAM)
    video.declaration.write_text(VOICE_ONLY, encoding="utf-8")
    report = prepared.options()
    from urdido import prepare

    planned = prepare.prepare(report)
    assert [row["take"] for row in planned["takes"]] == [
        "opening",
        "pitch-1-1",
        "close",
    ]
    assert prepared.calls == []
