"""UR89: a flat, rushed or falling-question sentence found before a person listens."""

import math
import shutil
import subprocess

import pytest

from urdido import prosody


def tone(seconds, hz_at):
    """8 kHz samples of a tone whose pitch follows `hz_at(t)`."""
    out, phase = [], 0.0
    for n in range(int(seconds * prosody.RATE)):
        phase += 2 * math.pi * hz_at(n / prosody.RATE) / prosody.RATE
        out.append(int(8000 * math.sin(phase)))
    return out


def words(*spans):
    return [{"text": t, "start": a, "end": b} for t, a, b in spans]


def test_a_frame_pitch_is_found_and_silence_has_none():
    frame = tone(0.04, lambda t: 200.0)
    assert prosody.pitch(frame) == pytest.approx(200, rel=0.05)
    assert prosody.pitch([0] * 320) is None


def test_a_monotone_read_is_flat_and_a_sweep_is_not():
    flat = prosody.measure(tone(1.0, lambda t: 180.0), words(("um", 0.0, 1.0)))
    sweep = prosody.measure(tone(1.0, lambda t: 150 + 150 * t), words(("um", 0.0, 1.0)))
    assert flat["range"] < 1.0 < 5.0 < sweep["range"]
    rules = {"min_range": 3.0}
    assert "it reads flat" in prosody.findings("Olha.", flat, rules)[0]
    assert prosody.findings("Olha.", sweep, rules) == []


def test_a_question_must_rise_at_its_end_and_a_fast_read_is_rushed():
    falling = prosody.measure(
        tone(1.0, lambda t: 260 - 100 * t), words(("ah", 0.0, 1.0))
    )
    assert falling["end"] < 0
    assert "question ending" in prosody.findings("Será?", falling, {})[0]
    fast = {"range": 6.0, "rate": 9.0, "end": 0.0}
    assert "reads rushed" in prosody.findings("Olha.", fast, {"max_rate": 7.0})[0]
    assert prosody.syllables("acelera") == 4


def test_each_sentence_of_a_take_is_measured_alone():
    pcm = tone(1.0, lambda t: 180.0) + tone(1.0, lambda t: 150 + 150 * t)
    heard = words(("parado.", 0.0, 1.0), ("subindo", 1.0, 2.0))
    found = prosody.check("Parado. Subindo!", heard, "", {"min_range": 3.0}, pcm=pcm)
    assert [f["sentence"] for f in found] == ["Parado."]


def sentences(*pairs):
    return [{"sentence": "s.", "range": r, "rate": v, "end": 0.0} for r, v in pairs]


def test_a_voice_profile_is_learned_from_enough_approved_sentences(tmp_path):
    entry = {"take": "intro", "language": "pt", "voice": "host"}
    prosody.approve(tmp_path, {**entry, "sentences": sentences((4.0, 5.0), (6.0, 6.5))})
    assert prosody.profile(tmp_path, "host") is None  # two sentences are not a profile
    prosody.approve(
        tmp_path,
        {
            **entry,
            "take": "outro",
            "sentences": sentences((5.0, 5.5), (3.5, 6.0), (7.0, 4.0)),
        },
    )
    prosody.approve(
        tmp_path,
        {
            **entry,
            "take": "other",
            "voice": "guest",
            "sentences": sentences((1.0, 9.0)),
        },
    )
    assert prosody.profile(tmp_path, "host") == {
        "min_range": 3.5,
        "max_rate": 6.5,
        "sentences": 5,
    }
    # Approving a take again replaces its entry rather than counting it twice.
    prosody.approve(tmp_path, {**entry, "sentences": sentences((4.0, 5.0))})
    assert prosody.profile(tmp_path, "host") is None


def test_the_profile_replaces_the_typed_bounds_it_has():
    typed = {"min_range": 3.0, "max_rate": 7.0}
    assert prosody.rules(typed, None) == typed
    assert prosody.rules(
        typed, {"min_range": 4.5, "max_rate": 6.0, "sentences": 9}
    ) == {"min_range": 4.5, "max_rate": 6.0}
    assert prosody.rules(None, {"min_range": 4.5, "max_rate": 6.0, "sentences": 9}) == {
        "min_range": 4.5,
        "max_rate": 6.0,
    }
    assert prosody.rules(None, None) == {}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_a_take_file_is_read_as_samples(tmp_path):
    take = tmp_path / "t.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=220:duration=0.5",
            str(take),
        ],
        check=True,
    )
    pcm = prosody.samples(str(take))
    assert len(pcm) == pytest.approx(0.5 * prosody.RATE, rel=0.05)
