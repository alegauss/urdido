"""UR83: a line read with its own direction and delivery; changing one is a retake."""

import json
from pathlib import Path

from urdido import prepare
from urdido.narration import Takes

SCRIPT = {
    "voice": "v",
    "model": "m",
    "style": 0.2,
    "speakers": {"tuki": {"voice": "t", "style": 0.4}},
    "read_by": {"outro": "tuki"},
    "delivery": {"chapter-1": {"style": 0.9}, "outro": {"stability": 0.3}},
    "directions": {"chapter-1": "hold the breath, then shout"},
    "intro": {"en": "Hi."},
    "chapters": {"1": {"card": {"en": "Go!"}, "result": {"en": "Done."}}},
    "outro": {"en": "Bye."},
}


def test_a_line_delivery_overrides_its_speaker_and_the_script():
    takes = Takes(SCRIPT, "narration")
    assert takes.voice_of("intro")["style"] == 0.2
    assert takes.voice_of("chapter-1")["style"] == 0.9
    outro = takes.voice_of("outro")
    assert outro["style"] == 0.4 and outro["stability"] == 0.3 and outro["voice"] == "t"


def test_a_direction_leads_the_line_the_voice_is_given():
    takes = Takes(SCRIPT, "narration")
    assert takes.said("chapter-1", "en", "Go!") == "[hold the breath, then shout] Go!"
    assert takes.said("intro", "en", "Hi.") == "Hi."


def test_a_changed_direction_makes_the_take_stale(tmp_path):
    take = tmp_path / "en" / "chapter-1.mp3"
    take.parent.mkdir()
    take.write_bytes(b"go")
    Path(str(take) + ".prov.json").write_text(
        json.dumps(
            {
                "prompt": "[hold the breath, then shout] Go!",
                "details": {"voice": "v", "delivery": {"style": 0.9}},
                "engine": {"model": "m"},
            }
        ),
        encoding="utf-8",
    )
    assert Takes(SCRIPT, str(tmp_path)).current(str(take), "en", "Go!")
    calmer = {**SCRIPT, "directions": {"chapter-1": "calmly"}}
    assert not Takes(calmer, str(tmp_path)).current(str(take), "en", "Go!")


def test_lines_of_their_own_delivery_are_bought_in_their_own_group():
    takes = Takes(SCRIPT, "narration")
    groups = prepare.grouped(takes, list(takes.lines), "en", "n/{locale}/{key}.mp3")
    by_line = {line["key"]: g for g in groups for line in g["lines"]}
    assert by_line["chapter-1"]["style"] == 0.9
    assert by_line["chapter-1"]["lines"][0]["text"].startswith("[hold the breath")
    assert by_line["intro"] is by_line["chapter-1-result"]
    assert by_line["outro"]["voice"] == "t" and by_line["outro"]["stability"] == 0.3
    assert len(groups) == 3
