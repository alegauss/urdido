"""UR120: what the voice reads apart from the text it is heard and captioned against."""

import json
from pathlib import Path

import pytest

from urdido import heard, prepare
from urdido.declaration import SCRIPT, walk
from urdido.narration import Takes

WRITTEN = "Tem 91% no Steam."
SAID = "Tem noventa e um por cento no Stím."
BASE = {
    "voice": "v",
    "model": "m",
    "intro": {"pt": WRITTEN},
    "chapters": {"1": {"card": {"pt": "Olha."}, "result": {"pt": "Pronto."}}},
    "outro": {"pt": "Tchau."},
}


def test_a_pronounce_key_ending_in_a_symbol_is_swapped():
    script = {**BASE, "pronounce": {"pt": {"91%": "noventa e um por cento"}}}
    takes = Takes(script, "narration")
    assert takes.spoken("pt", WRITTEN) == "Tem noventa e um por cento no Steam."


def test_a_pronounce_word_is_still_swapped_whole():
    script = {**BASE, "pronounce": {"pt": {"Steam": "Stím"}}}
    takes = Takes(script, "narration")
    assert takes.spoken("pt", "Steam, Steamy e Steam.") == "Stím, Steamy e Stím."


def test_say_is_what_the_voice_is_given():
    script = {**BASE, "say": {"intro": {"pt": SAID}}}
    takes = Takes(script, "narration")
    assert takes.said("intro", "pt", WRITTEN) == SAID
    assert takes.said("outro", "pt", "Tchau.") == "Tchau."
    groups = prepare.grouped(takes, ["intro"], "pt", "n/{locale}/{key}.mp3")
    assert groups[0]["lines"][0]["text"] == SAID


def test_a_say_line_is_heard_against_its_written_text():
    words = [
        {"text": t, "start": i * 0.3, "end": i * 0.3 + 0.25}
        for i, t in enumerate(SAID.split(" "))
    ]
    found = heard.compare(WRITTEN, words, {"Steam": "Stím"})
    assert found == {"refused": [], "missing": [], "added": []}


def _bought(folder: Path, prompt: str) -> Path:
    take = folder / "pt" / "intro.mp3"
    take.parent.mkdir(parents=True)
    take.write_bytes(b"take")
    Path(f"{take}.prov.json").write_text(
        json.dumps(
            {"prompt": prompt, "details": {"voice": "v"}, "engine": {"model": "m"}}
        ),
        encoding="utf-8",
    )
    return take


def test_a_changed_say_makes_the_take_stale(tmp_path):
    take = _bought(tmp_path, SAID)
    script = {**BASE, "say": {"intro": {"pt": SAID}}}
    # The chaptered build asks with no language: the take's folder names it.
    assert Takes(script, str(tmp_path)).current(str(take), None, WRITTEN)
    changed = {**BASE, "say": {"intro": {"pt": SAID.replace("por cento", "porcento")}}}
    assert not Takes(changed, str(tmp_path)).current(str(take), "pt", WRITTEN)
    assert not Takes(BASE, str(tmp_path)).current(str(take), "pt", WRITTEN)


@pytest.mark.parametrize(
    ("say", "message"),
    [
        ({"chapter-9": {"pt": "x"}}, "say names chapter-9"),
        ({"intro": "Tem noventa"}, "give it a text per language"),
    ],
)
def test_a_say_the_script_cannot_hold_is_refused(say, message):
    with pytest.raises(ValueError, match=message):
        Takes({**BASE, "say": say}, "narration")


def test_say_never_respells_a_line_bought_by_sentence():
    script = {**BASE, "by_sentence": ["intro"], "say": {"intro": {"pt": "x"}}}
    with pytest.raises(ValueError, match="by_sentence"):
        Takes(script, "narration")


def test_the_script_schema_takes_say():
    found: list[str] = []
    walk({**BASE, "say": {"intro": {"pt": "x"}}}, SCRIPT, "script.json", "", found)
    assert found == []
    walk({**BASE, "say": {"intro": {"pt": 3}}}, SCRIPT, "script.json", "", found)
    assert found and "takes a string" in found[0]
