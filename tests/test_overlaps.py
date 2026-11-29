"""UR87: takes timed by their sound, and two heard at once refused in the plan."""

import shutil
import subprocess

import pytest

from urdido import overlaps
from urdido.errors import Refused

LOG = (
    "[silencedetect] silence_start: 0\n[silencedetect] silence_end: 0.3 | dur 0.3\n"
    "[silencedetect] silence_start: 2.6\n[silencedetect] silence_end: 3 | dur 0.4\n"
)


def test_a_take_speech_leaves_out_its_lead_in_and_its_tail():
    assert overlaps.edges(LOG, 3.0) == (0.3, 2.6)
    assert overlaps.edges("", 3.0) == (0.0, 3.0)


def plan(*takes):
    return {
        "spoken": {
            "pt-BR": [
                {"at": at, "length": 3.0, "file": f"t/{name}.mp3"} for name, at in takes
            ]
        }
    }


def speech(take):
    return (0.2, 2.8)


def test_two_takes_heard_at_once_are_refused_by_name():
    found = overlaps.problems(
        plan(("chapter-1", 0.0), ("chapter-2", 2.5)), sound_of=speech
    )
    assert found == [
        "pt-BR: chapter-2 starts at 2.70 s, while chapter-1 is still heard until 2.80 s"
    ]
    with pytest.raises(Refused, match="takes overlap"):
        overlaps.refuse(plan(("a", 0.0), ("b", 2.5)), sound_of=speech)


def test_a_pause_under_the_declared_breath_is_refused():
    takes = plan(("a", 0.0), ("b", 2.8))  # b's speech at 3.0, a's ends at 2.8
    assert overlaps.problems(takes, sound_of=speech) == []
    (short,) = overlaps.problems(takes, breath=0.35, sound_of=speech)
    assert "a 0.20 s pause, under the declared breath of 0.35 s" in short


def test_an_explainer_plan_is_read_by_its_segments():
    made = {
        "segments": [
            {"voice_at": 0.4, "voice": 3.0, "file": "t/intro.mp3"},
            {"voice_at": 3.5, "voice": 3.0, "file": "t/outro.mp3"},
        ]
    }
    assert overlaps.placed_takes(made)[""][1]["at"] == 3.5
    assert overlaps.problems(made, sound_of=speech) == []


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_a_real_take_is_measured_by_its_sound(tmp_path):
    take = tmp_path / "line.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=mono:d=0.5",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=300:duration=1",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=mono:d=0.6",
            "-filter_complex",
            "[0:a][1:a][2:a]concat=n=3:v=0:a=1",
            str(take),
        ],
        check=True,
    )
    first, last = overlaps.sound(str(take), 2.1)
    assert first == pytest.approx(0.5, abs=0.1)
    assert last == pytest.approx(1.5, abs=0.1)
