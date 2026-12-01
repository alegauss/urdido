"""UR91: one page to review a cut's voice, sentence by sentence."""

import json

from test_endings import tone
from urdido import prosody, voicepage
from urdido.cache import file_hash

PLAN = {
    "spoken": {
        "en": [
            {"at": 1.0, "file": "", "length": 2.0, "text": "Look at it. It is big."},
        ]
    },
    "shots": [
        {"src": "dolmen", "start": 0.0, "at": 40.0, "moment": 41.5, "speed": 1.0,
         "word": "big"},
    ],
}  # fmt: skip


def take(tmp_path, words):
    file = tmp_path / "en" / "intro.mp3"
    file.parent.mkdir()
    file.write_bytes(b"take")
    file.with_suffix(".words.json").write_text(
        json.dumps({"sha256": file_hash(file), "words": words}), encoding="utf-8"
    )
    return file


WORDS = [
    {"text": "Look", "start": 0.1, "end": 0.3},
    {"text": "at", "start": 0.3, "end": 0.4},
    {"text": "it.", "start": 0.4, "end": 0.6},
    {"text": "It", "start": 1.0, "end": 1.1},
    {"text": "is", "start": 1.1, "end": 1.2},
    {"text": "small.", "start": 1.2, "end": 1.6},
]


def plan_for(file):
    data = json.loads(json.dumps(PLAN))
    data["spoken"]["en"][0]["file"] = str(file)
    return data


def test_each_sentence_has_what_was_heard_its_place_and_its_curves(
    tmp_path, monkeypatch
):
    file = take(tmp_path, WORDS)
    monkeypatch.setattr(prosody, "samples", lambda f: tone([(0.1, 0.6), (1.0, 1.6)]))
    found = voicepage.review(plan_for(file), {}, "en")
    first, second = found["takes"][0]["sentences"]
    assert first["sentence"] == "Look at it." and first["heard"] == "Look at it."
    assert (first["start"], first["pause"]) == (1.1, None)
    assert second["start"] == 2.0 and second["pause"] == 0.4  # 1.6 s to 2.0 s
    assert [(m["status"], m["word"]) for m in second["marks"]] == [
        ("missing", "big."),
        ("added", "small."),
    ]
    assert first["marks"] == []
    assert first["wave"] and max(first["wave"]) > 0
    assert first["pitch"] and 140 < first["pitch"][0][1] < 160
    assert "pace" in first and "fall" in first


def test_the_ledger_of_a_best_of_take_is_shown(tmp_path, monkeypatch):
    file = take(tmp_path, WORDS)
    monkeypatch.setattr(prosody, "samples", lambda f: tone([(0.1, 1.6)]))
    ledger = {"text": "x", "direction": None, "why": "the fewest faults: differs 1",
              "takes": [{"file": "intro.mp3", "kept": True},
                        {"file": "intro.retake-1.mp3", "kept": False}]}  # fmt: skip
    file.with_name("intro.takes.json").write_text(json.dumps(ledger), encoding="utf-8")
    found = voicepage.review(plan_for(file), {}, "en")
    assert found["takes"][0]["ledger"]["why"] == "the fewest faults: differs 1"
    out = voicepage.write(found, tmp_path, "promo", None)
    text = out.read_text("utf-8")
    assert "Kept: the fewest faults: differs 1; it beat 1 other take." in text
    assert '<svg class="wave"' in text
    assert (tmp_path / "review" / "voice.en.json").is_file()


def test_a_take_without_word_times_says_so(tmp_path):
    file = tmp_path / "en" / "intro.mp3"
    file.parent.mkdir()
    file.write_bytes(b"take")
    found = voicepage.review(plan_for(file), {}, "en")
    assert "word times" in found["takes"][0]["sentences"][0]["unheard"]


def test_a_pinned_moment_is_the_second_its_word_is_on_screen():
    assert voicepage.pinned(PLAN) == [{"src": "dolmen", "word": "big", "at": 1.5}]


def test_an_explainer_plan_places_its_segments():
    data = {"segments": [{"take": "intro", "file": "a.mp3", "voice_at": 0.4,
                          "voice": 2.0, "text": "Hi."}]}  # fmt: skip
    assert voicepage.placed(data, "") == [
        {"take": "intro", "file": "a.mp3", "at": 0.4, "length": 2.0, "text": "Hi."}
    ]
