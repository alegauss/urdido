"""UR95: a take whose last word is cut short, or whose statement ends level."""

import array
import json
import math

import pytest

from urdido import prosody


def tone(spans, seconds=3.0, hz=150.0):
    """Samples at prosody's rate: a tone over each (start, end) span, else silence."""
    pcm = array.array("h", [0] * int(seconds * prosody.RATE))
    for start, end in spans:
        for i in range(int(start * prosody.RATE), int(end * prosody.RATE)):
            pcm[i] = int(8000 * math.sin(2 * math.pi * hz * i / prosody.RATE))
    return pcm


@pytest.mark.parametrize(
    ("sentence", "heard", "count"),
    [
        ("Nos anos noventa.", "noventa", 3),
        ("Nos anos noventa.", "90", 3),  # the number Whisper writes in digits
        ("Custa vinte e cinco.", "25", 5),  # vinte e cinco, its spoken run
        ("Custa 90.", "90", None),  # the script's own digits say nothing of the sound
        ("É bom.", "bom", 1),
    ],
)
def test_the_last_words_syllables_are_counted_as_they_are_said(sentence, heard, count):
    assert prosody.last_syllables(sentence, heard) == count


def test_a_last_word_the_voice_stops_inside_is_cut():
    words = [{"text": "anos", "start": 0.5, "end": 0.9},
             {"text": "noventa", "start": 1.0, "end": 1.05}]  # fmt: skip
    whole = prosody.pace(tone([(0.5, 0.9), (1.0, 1.36)]), "Anos noventa.", words, 2.5)
    cut = prosody.pace(tone([(0.5, 0.9), (1.0, 1.08)]), "Anos noventa.", words, 2.5)
    assert whole == pytest.approx(0.12, abs=0.005)  # the voice ran past the word's time
    assert cut < prosody.PACE
    assert prosody.cut({"pace": whole}, {}) is None
    assert "cut short" in prosody.cut({"pace": cut}, {})
    assert prosody.cut({"pace": None}, {}) is None


def test_a_cut_take_is_named_without_a_pitch_track(monkeypatch):
    words = [{"text": "anos", "start": 0.5, "end": 0.9},
             {"text": "noventa", "start": 1.0, "end": 1.05}]  # fmt: skip
    monkeypatch.setattr(prosody, "track", lambda *a: pytest.fail("no pitch is needed"))
    found = prosody.check("Anos noventa.", words, "take.mp3", {}, tone([(0.5, 1.08)]))
    assert len(found) == 1 and found[0]["cut"] and "cut short" in found[0]["why"]


def test_the_voice_is_never_read_into_the_next_sentence():
    words = [{"text": "Bom", "start": 0.2, "end": 0.3},
             {"text": "Sim", "start": 0.5, "end": 0.9}]  # fmt: skip
    rows = prosody.each("Bom. Sim.", words, "t.mp3", tone([(0.2, 0.32), (0.5, 0.9)]),
                        pitched=False)  # fmt: skip
    assert rows[0]["pace"] == pytest.approx(0.12, abs=0.005)  # stops at 0.32, not 0.9


def test_a_closing_fall_is_the_last_stretch_against_the_median():
    level = [(t / 100, 200.0) for t in range(100)]
    falling = level[:70] + [(t / 100, 140.0) for t in range(70, 100)]
    assert prosody.fall(level) == 0
    assert prosody.fall(falling) < -6
    assert prosody.fall(level[:3]) is None


def approved(tmp_path, falls):
    sentences = [
        {"sentence": f"Frase {n}.", "range": 4.0, "rate": 5.0, "end": -1.0,
         "fall": fall, "pace": 0.2}
        for n, fall in enumerate(falls)
    ]  # fmt: skip
    entry = {"take": "intro", "language": "pt", "voice": "tuki", "sentences": sentences}
    (tmp_path / prosody.LEDGER).write_text(json.dumps([entry]), encoding="utf-8")


def test_a_voice_that_falls_as_a_rule_is_held_to_its_fall(tmp_path):
    approved(tmp_path, [-6.1, -5.0, -7.2, -6.5, -4.8])
    learned = prosody.profile(tmp_path, "tuki")
    assert learned["max_fall"] == pytest.approx(-6.1 * prosody.SHARE)
    bounds = prosody.rules({}, learned)
    level = {"range": 4.0, "rate": 5.0, "end": 0.0, "fall": -1.0}
    assert any(
        "stops level" in why for why in prosody.findings("É gostosa.", level, bounds)
    )
    assert prosody.findings("É gostosa?", level, bounds) == []  # a question may rise


def test_a_voice_that_closes_level_is_not_held_to_a_fall(tmp_path):
    approved(tmp_path, [-1.9, -1.0, -2.2, -1.5, -0.4])
    assert "max_fall" not in prosody.profile(tmp_path, "tuki")
    approved(tmp_path, [-6.0, -6.0])  # fewer than ENOUGH: no profile, no fall
    assert prosody.profile(tmp_path, "tuki") is None


def two_tones(spans, seconds=2.0):
    """Samples with a tone of its own pitch over each (start, end, hz) span."""
    pcm = array.array("h", [0] * int(seconds * prosody.RATE))
    for start, end, hz in spans:
        for i in range(int(start * prosody.RATE), int(end * prosody.RATE)):
            pcm[i] = int(8000 * math.sin(2 * math.pi * hz * i / prosody.RATE))
    return pcm


def test_the_close_is_read_where_the_voice_stops_not_where_the_word_ends():
    # UR122: the transcript closes the last word at 1.0 s; the voice falls until 1.35 s.
    words = [{"text": "Ela", "start": 0.2, "end": 0.6},
             {"text": "cai", "start": 0.6, "end": 1.0}]  # fmt: skip
    pcm = two_tones([(0.2, 1.0, 200.0), (1.0, 1.35, 140.0)])
    measured = prosody.measure(pcm, words, "Ela cai.", until=1.9)
    assert measured["fall"] < -5
    assert prosody.findings("Ela cai.", measured, {"max_fall": -2.5}) == []


def test_a_close_with_too_few_voiced_frames_reports_no_fall():
    level = [(t / 100, 200.0) for t in range(100)]
    assert prosody.fall(level, stops=0.99) == 0
    assert prosody.fall(level[:-30], stops=0.99) is None  # under 3 frames in the close
    assert prosody.fall(level, stops=2.0) is None  # nothing voiced in the close


def test_an_exclamation_may_close_level(tmp_path):
    level = {"range": 4.0, "rate": 5.0, "end": 0.0, "fall": -0.5}
    assert prosody.findings("Nem dá dois reais!", level, {"max_fall": -2.5}) == []
    assert prosody.findings("Nem dá dois reais.", level, {"max_fall": -2.5})
    approved(tmp_path, [-6.1, -5.0, -7.2, -6.5, -4.8])
    rows = json.loads((tmp_path / prosody.LEDGER).read_text(encoding="utf-8"))
    for row in rows[0]["sentences"]:
        row["sentence"] = row["sentence"].replace(".", "!")
    (tmp_path / prosody.LEDGER).write_text(json.dumps(rows), encoding="utf-8")
    assert "max_fall" not in prosody.profile(tmp_path, "tuki")  # no statement to learn
