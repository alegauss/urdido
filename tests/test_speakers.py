"""UR80: a script read by more than one voice, each line by its declared speaker."""

import json
from pathlib import Path

import pytest

from test_preflight import cut  # noqa: F401  (the preflight fixture)
from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import prepare
from urdido.narration import Takes

SCRIPT = {
    "voice": "capi-voice",
    "model": "m1",
    "style": 0.3,
    "speakers": {"tuki": {"voice": "tuki-voice", "style": 0.7}},
    "read_by": {"outro": "tuki"},
    "intro": {"en": "Hi."},
    "chapters": {},
    "outro": {"en": "Bye."},
}


def test_a_line_is_read_in_its_speaker_voice_the_rest_in_the_script():
    takes = Takes(SCRIPT, "narration")
    assert takes.voice_of("intro")["voice"] == "capi-voice"
    outro = takes.voice_of("outro")
    assert outro["voice"] == "tuki-voice" and outro["model"] == "m1"
    assert outro["style"] == 0.7 and takes.speaker_of("outro") == "tuki"


@pytest.mark.parametrize(
    ("read_by", "message"),
    [({"nowhere": "tuki"}, "no line for"), ({"outro": "ghost"}, "does not declare")],
)
def test_a_speaker_or_line_read_by_does_not_know_is_refused(read_by, message):
    with pytest.raises(ValueError, match=message):
        Takes({**SCRIPT, "read_by": read_by}, "narration")


def test_a_take_is_current_only_in_its_own_speaker_voice(tmp_path):
    take = tmp_path / "en" / "outro.mp3"
    take.parent.mkdir()
    take.write_bytes(b"bye")

    def recorded(voice):
        Path(str(take) + ".prov.json").write_text(
            json.dumps(
                {
                    "prompt": "Bye.",
                    "details": {"voice": voice, "delivery": {"style": 0.7}},
                    "engine": {"model": "m1"},
                }
            ),
            encoding="utf-8",
        )

    takes = Takes(SCRIPT, str(tmp_path))
    recorded("tuki-voice")
    assert takes.current(str(take), "en", "Bye.")
    recorded("capi-voice")  # a change of speaker is a retake
    assert not takes.current(str(take), "en", "Bye.")


def test_captions_name_a_speaker_when_the_voice_changes():
    from urdido import captions

    script = {
        **SCRIPT,
        "speakers": {"tuki": {"voice": "t", "name": "Tuki"}},
        "read_by": {"chapter-1-result": "tuki", "outro": "tuki"},
    }
    placed = [
        {"at": 0.0, "length": 2.0, "text": "Hi.", "file": "en/intro.mp3"},
        {"at": 3.0, "length": 2.0, "text": "Fact.", "file": "en/chapter-1-result.mp3"},
        {"at": 6.0, "length": 2.0, "text": "Bye.", "file": "en/outro.mp3"},
    ]
    texts = [c.text for c in captions.narration_cues(placed, script=script)]
    assert texts == ["Hi.", "Tuki: Fact.", "Bye."]  # once per change of voice
    assert [c.text for c in captions.narration_cues(placed)] == ["Hi.", "Fact.", "Bye."]


def test_prepare_asks_voice_lines_once_per_speaker(prepared, monkeypatch):  # noqa: F811
    # In place: the voice fake judges currency from the fixture's own script.
    prepared.cut.script.update(
        speakers={"tuki": {"voice": "tuki"}}, read_by={"outro": "tuki"}
    )
    prepared.cut.write("script.json", prepared.cut.script)
    asked = []

    def listening(root, lines_file, *args, **kwargs):
        payload = json.loads(Path(lines_file).read_text("utf-8"))
        asked.append(
            (
                payload["voice"],
                [line["key"] for line in payload["lines"]],
                bool(kwargs.get("spend")),
            )
        )
        return prepared.voice(root, lines_file, *args, **kwargs)

    monkeypatch.setattr(prepare, "voice", listening)
    report = prepare.prepare(prepared.options())
    assert sorted(asked) == [("test", ["intro"], False), ("tuki", ["outro"], False)]
    assert report["read_by"] == {"outro": "tuki"}
    outro = next(r for r in report["takes"] if r["take"] == "outro")
    assert outro["voice_needed"]  # bought in the script's voice, now tuki's line
    asked.clear()
    prepare.prepare(
        prepared.options(execute=True, authorize_take=["outro"], max_cost=0.1)
    )
    assert ("tuki", ["outro"], True) in asked
    assert not any(voice == "test" and spend for voice, _, spend in asked)
