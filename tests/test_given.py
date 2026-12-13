"""UR124: a take urdido did not buy, given by file, placed like a bought one."""

from pathlib import Path

import pytest

from test_preflight import cut  # noqa: F401  (the preflight fixture)
from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import prepare
from urdido.declaration import SCRIPT, walk
from urdido.narration import Takes

SCRIPT_DOC = {
    "voice": "v",
    "model": "m",
    "intro": {"en": "Hi."},
    "chapters": {"1": {"card": {"en": "Go."}, "result": {"en": "Done."}}},
    "outro": {"en": "Bye."},
}


def test_a_given_take_is_the_line_take_without_a_record(tmp_path, monkeypatch):
    voice = tmp_path / "voz" / "abertura.mp3"
    voice.parent.mkdir()
    voice.write_bytes(b"recorded by hand")
    script = {**SCRIPT_DOC, "given": {"intro": {"en": "../voz/abertura.mp3"}}}
    takes = Takes(script, str(tmp_path / "narration"), tempo=1.2)
    assert Path(takes.source_file("en", "intro")) == voice
    assert Path(takes.take_file("en", "intro")) == voice  # never stretched
    assert takes.current(takes.take_file("en", "intro"), "en", "Hi.")
    monkeypatch.setattr("urdido.media.seconds", lambda f: 1.5)
    placed = takes.takes("intro", ["en"])
    assert [(Path(t.file), t.length, t.text) for t in placed] == [(voice, 1.5, "Hi.")]


def test_a_line_not_given_in_a_language_is_bought_there(tmp_path):
    script = {**SCRIPT_DOC, "given": {"intro": {"pt-BR": "/abs/abertura.mp3"}}}
    takes = Takes(script, str(tmp_path))
    assert takes.given_file("en", "intro") is None
    assert takes.source_file("en", "intro") == str(tmp_path / "en" / "intro.mp3")
    assert not takes.current(takes.source_file("en", "intro"), "en", "Hi.")


def test_a_missing_given_file_is_not_current(tmp_path):
    script = {**SCRIPT_DOC, "given": {"intro": {"en": "voz/abertura.mp3"}}}
    takes = Takes(script, str(tmp_path))
    assert not takes.current(takes.take_file("en", "intro"), "en", "Hi.")


@pytest.mark.parametrize(
    ("given", "extra", "message"),
    [
        ({"chapter-9": {"en": "x.mp3"}}, {}, "given names chapter-9"),
        ({"intro": "x.mp3"}, {}, "give it a file per language"),
        ({"intro": {"en": "x.mp3"}}, {"by_sentence": ["intro"]}, "by_sentence"),
    ],
)
def test_a_given_the_script_cannot_hold_is_refused(given, extra, message):
    with pytest.raises(ValueError, match=message):
        Takes({**SCRIPT_DOC, **extra, "given": given}, "narration")


def test_the_script_schema_takes_given():
    found: list[str] = []
    doc = {**SCRIPT_DOC, "given": {"intro": {"en": "x.mp3"}}}
    walk(doc, SCRIPT, "s.json", "", found)
    assert found == []


def test_prepare_never_plans_nor_buys_a_given_take(prepared):  # noqa: F811
    video = prepared.cut
    voice = video.folder / "voz" / "outro.mp3"
    voice.parent.mkdir()
    voice.write_bytes(b"recorded by hand")
    video.script["given"] = {"outro": {"en": "../voz/outro.mp3"}}
    video.write("script.json", video.script)
    report = prepare.prepare(prepared.options())
    assert "outro" not in [row["take"] for row in report["takes"]]
    with pytest.raises(ValueError, match="outro: the script gives this take as a file"):
        prepare.prepare(prepared.options(take=["outro"]))
    with pytest.raises(ValueError, match="never buys it"):
        prepare.prepare(prepared.options(), retake=["outro"])
    assert voice.read_bytes() == b"recorded by hand"
