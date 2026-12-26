"""UR141: a cloned voice's takes held to the recording of the person it came from."""

import json
import math
from pathlib import Path

import pytest

from test_prepare import prepared  # noqa: F401  (the prepare fixture)
from urdido import best, prepare, prosody, providers, reference
from urdido.errors import Refused
from urdido.narration import Takes


def sound(*parts):
    """8 kHz samples: (seconds, True) a 180 Hz tone, (seconds, False) silence."""
    out = []
    for seconds, voiced in parts:
        for n in range(int(seconds * prosody.RATE)):
            wave = 8000 * math.sin(2 * math.pi * 180 * n / prosody.RATE)
            out.append(int(wave) if voiced else 0)
    return out


def words(*spans):
    return [{"text": t, "start": a, "end": b} for t, a, b in spans]


LINE = "Um dia ela veio. E ficou bem."
TAKE = sound((1.0, True), (0.6, False), (0.5, True), (0.5, False), (0.5, True))
#: "E" is timed from the silence before it, as a transcriber times it.
HEARD = words(
    ("Um", 0.0, 0.2),
    ("dia", 0.2, 0.4),
    ("ela", 0.4, 0.6),
    ("veio.", 0.6, 1.0),
    ("E", 1.05, 1.75),
    ("ficou", 1.75, 2.1),
    ("bem.", 2.6, 3.1),
)


def test_a_pause_is_read_from_the_samples_and_given_to_the_mark_beside_it():
    found = prosody.pauses(LINE, HEARD, TAKE)
    assert [(p["after"], p["mark"]) for p in found] == [
        ("veio.", True),
        ("ficou", False),
    ]
    assert [p["seconds"] for p in found] == pytest.approx([0.6, 0.5], abs=0.03)


def test_a_long_pause_and_a_split_phrase_are_named():
    rules = {"max_pause": 0.55, "max_inner": 0.35}
    why = [f["why"] for f in prosody.check(LINE, HEARD, "", rules, pcm=TAKE)]
    assert any('after "veio."' in w and "too long" in w for w in why)
    assert any('after "ficou"' in w and "the phrase is split" in w for w in why)
    easy = {"max_pause": 0.8, "max_inner": 0.6}
    assert prosody.check(LINE, HEARD, "", easy, pcm=TAKE) == []


def test_a_word_misheard_never_splits_a_phrase():
    heard = [dict(w) for w in HEARD]
    heard[5]["text"] = "picou"
    assert prosody.pauses(LINE, heard, TAKE)[1]["mark"] is None
    assert prosody.check(LINE, heard, "", {"max_inner": 0.3}, pcm=TAKE) == []


ROWS = [
    {"sentence": "Tudo começou com uma ideia simples.", "range": 6.0, "rate": 6.0},
    {"sentence": "Oi!", "range": 8.0, "rate": 11.0},
    {"sentence": "E sabe o que aconteceu?", "range": 9.0, "rate": 9.0},
]


def test_a_recording_gives_its_voice_bounds():
    rows = [{**row, "end": end} for row, end in zip(ROWS, (1, 1, -2), strict=True)]
    pauses = [{"seconds": 0.6, "mark": True}, {"seconds": 0.2, "mark": False}]
    assert reference.learned(rows, pauses) == {
        "min_range": 3.9,
        "max_rate": 7.5,  # a two-word greeting says nothing of the rate
        "range": 8.0,
        "sentences": 3,
        "max_pause": 0.75,
        "max_inner": reference.INNER,
        "questions_fall": True,
    }
    hurried = reference.learned(rows, [{"seconds": 0.13, "mark": True}])
    assert hurried["max_pause"] == reference.MARKED  # UR142: read without a stop
    rising = [{**row, "end": 2.0} for row in ROWS]
    learned = reference.learned(rising, [])
    assert "questions_fall" not in learned and "max_pause" not in learned


def test_a_person_whose_questions_fall_may_ask_so():
    row = {"range": 6.0, "rate": 5.0, "end": -3.0}
    assert prosody.findings("Será?", row, {})
    assert prosody.findings("Será?", row, {"questions_fall": True}) == []


def test_the_recording_stands_between_the_approved_takes_and_the_typed_bounds():
    typed = {"min_range": 3.0, "min_pace": 0.1}
    recorded = {"min_range": 4.0, "max_pause": 0.8, "sentences": 5}
    assert prosody.rules(typed, None, recorded) == {
        "min_range": 4.0,
        "min_pace": 0.1,
        "max_pause": 0.8,
    }
    learned = {"min_range": 5.0, "max_rate": 6.0, "sentences": 9}
    assert prosody.rules(typed, learned, recorded)["min_range"] == 5.0


def test_a_tie_goes_to_the_take_nearest_the_recording():
    faults = {"refused": 0, "cut": 0, "differs": 1, "prosody": 0}
    near, far = {**faults, "away": 0.4}, {**faults, "away": 3.0}
    assert best.rank(near) < best.rank(far)
    assert best.rank({**far, "differs": 0}) < best.rank(near)
    assert best.clean({**faults, "differs": 0, "away": 2.0})


def test_a_line_takes_the_reference_of_the_voice_that_reads_it():
    script = {
        "voice": "v",
        "reference": "own.flac",
        "speakers": {"a": {"voice": "a", "reference": "a.flac"}, "b": {"voice": "b"}},
        "read_by": {"one": "a", "two": "b"},
        "lines": {n: {"en": "Hi."} for n in ("one", "two", "three")},
    }
    takes = Takes(script, "narration")
    assert [takes.reference_of(n) for n in ("one", "two", "three")] == [
        "a.flac",
        None,  # never held to another person's recording
        "own.flac",
    ]


SAID = "Oi. Tudo bem. Ela veio hoje."


@pytest.fixture
def recorded(tmp_path, monkeypatch):
    voice = tmp_path / "host.flac"
    voice.write_bytes(b"voice")
    voice.with_suffix(".txt").write_text(SAID, encoding="utf-8")
    heard = []

    def hear(root, take, text):
        heard.append(take)
        return [
            {"text": w, "start": i * 0.5, "end": i * 0.5 + 0.4}
            for i, w in enumerate(SAID.split())
        ]

    monkeypatch.setattr(providers, "heard", hear)
    monkeypatch.setattr(prosody, "samples", lambda file: sound((3.0, True)))
    monkeypatch.setattr(prosody, "fine_samples", lambda file: None)
    return voice, heard


def test_a_recording_is_heard_once_from_a_copy(tmp_path, recorded):
    voice, heard = recorded
    first = reference.bounds(tmp_path, voice)
    assert first["sentences"] == 3
    assert reference.bounds(tmp_path, voice) == first and len(heard) == 1
    assert not heard[0].endswith("host.flac")  # nothing is written beside the voice


def test_a_recording_without_its_words_or_with_others_is_refused(tmp_path, recorded):
    voice, _ = recorded
    voice.with_suffix(".txt").write_text("Outro texto, bem diferente.", "utf-8")
    with pytest.raises(Refused, match="is not what host.flac says"):
        reference.bounds(tmp_path, voice)
    voice.with_suffix(".txt").unlink()
    with pytest.raises(Refused, match="as a .txt of the same name"):
        reference.bounds(tmp_path, voice)


def test_prepare_holds_a_take_to_its_voice_reference(prepared, monkeypatch):  # noqa: F811
    prepared.cut.script["reference"] = "host.flac"
    prepared.cut.write("script.json", prepared.cut.script)
    asked, held = [], []

    def bounds(root, recording):
        asked.append(Path(recording).name)
        return {"max_pause": 0.8, "sentences": 4}

    def check(line, words, file, rules, pcm=None, rows=None):
        held.append(json.loads(json.dumps(rules)))
        return []

    monkeypatch.setattr(reference, "bounds", bounds)
    monkeypatch.setattr(prosody, "check", check)
    prepare.prepare(prepared.options())
    assert set(asked) == {"host.flac"} and held[0] == {"max_pause": 0.8}
