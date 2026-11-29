"""UR77: a shot's footage starts past black, logos and still cards, measured."""

import json
import shutil
import subprocess

import pytest

from urdido import window
from urdido.errors import DeclarationError, Refused
from urdido.pipelines import explainer

LOG = (
    "[blackdetect @ 0x1] black_start:0 black_end:1.8 black_duration:1.8\n"
    "[freezedetect @ 0x2] lavfi.freezedetect.freeze_start: 1.8\n"
    "[freezedetect @ 0x2] lavfi.freezedetect.freeze_end: 4.2\n"
    "[freezedetect @ 0x2] lavfi.freezedetect.freeze_start: 20\n"
)


def test_black_and_frozen_spans_merge_and_the_first_clean_stretch_wins():
    bad = window.intervals(LOG)
    assert bad == [(0.0, 4.2), (20.0, float("inf"))]
    assert window.first_clean(bad, 6.0, 30.0) == 4.2
    assert window.first_clean(bad, 16.0, 30.0) is None  # 4.2 + 16 runs into 20
    assert window.window("t.mp4", 6.0, 30.0, log=LOG) == 4.2
    with pytest.raises(Refused, match="no 16.0 s stretch free of black"):
        window.window("t.mp4", 16.0, 30.0, log=LOG)


def plan_with(shots, catalogue_window):
    script = {"intro": {"en": "Hi."}, "chapters": {}, "outro": {"en": "Bye."}}
    doc = {
        "title": "T",
        "segments": [
            {"take": "intro", "shots": shots},
            {"take": "outro", "shots": [{"src": "b", "at": 0}]},
        ],
    }
    return explainer.plan(
        script,
        doc,
        "en",
        take_file=lambda name: __file__,
        # A take of 3 s, and 60 s of footage to place the shot in.
        seconds=lambda path: 3.0 if str(path) == __file__ else 60.0,
        source_file=lambda src: f"{src}.mp4",
        words_of=lambda segment: [],
        window=catalogue_window,
    )


def test_an_auto_shot_is_planned_from_the_measured_window():
    asked = []

    def measured(path, need, length):
        asked.append((path, round(need, 3), length))
        return 4.2

    made = plan_with([{"src": "trailer", "at": "auto"}], measured)
    shot = made["shots"][0]
    assert shot["at"] == 4.2 and shot["window"] == "auto"
    assert asked[0][0] == "trailer.mp4"
    assert "window" not in made["shots"][1]


def moment_plan(word, moment=6.0, footage=60.0):
    script = {"intro": {"en": "Hi."}, "chapters": {}, "outro": {"en": "Bye."}}
    doc = {
        "title": "T",
        "segments": [
            {
                "take": "intro",
                "shots": [{"src": "race", "moment": moment, "word": word}],
            },
            {"take": "outro", "shots": [{"src": "b", "at": 0}]},
        ],
    }
    words = [
        {"text": "acelera", "start": 1.5, "end": 2.0},
        {"text": "carrinho", "start": 2.1, "end": 2.6},
    ]
    return explainer.plan(
        script,
        doc,
        "en",
        take_file=lambda name: __file__,
        seconds=lambda path: 3.0 if str(path) == __file__ else footage,
        source_file=lambda src: f"{src}.mp4",
        words_of=lambda segment: words,
        lead=0.4,
    )


def test_a_moment_lands_on_its_word_and_moves_with_the_take():
    made = moment_plan("acelera")
    shot = made["shots"][0]
    said = made["segments"][0]["voice_at"] + 1.5
    assert shot["at"] == pytest.approx(6.0 - (said - shot["start"]))
    assert shot["word"] == "acelera"


def test_a_moment_with_too_little_footage_or_a_missing_word_is_refused():
    with pytest.raises(DeclarationError, match="more footage before its moment"):
        moment_plan("acelera", moment=0.5)
    with pytest.raises(DeclarationError, match="past the end of its footage"):
        moment_plan("acelera", moment=7.5, footage=8.0)
    with pytest.raises(DeclarationError, match="heard 0 times"):
        moment_plan({"text": "freia", "occurrence": 1})


def test_a_shot_at_neither_a_second_nor_auto_is_refused():
    with pytest.raises(DeclarationError, match='at is a second or "auto"'):
        plan_with([{"src": "trailer", "at": "start"}], lambda *a: 0)


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not here",
)
def test_a_real_trailer_lead_in_is_skipped(tmp_path):
    clip = tmp_path / "trailer.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=black:size=320x240:rate=30:duration=2",
            "-f",
            "lavfi",
            "-i",
            "color=red:size=320x240:rate=30:duration=2",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x240:rate=30:duration=6",
            "-filter_complex",
            "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p",
            str(clip),
        ],
        check=True,
    )
    start = window.window(str(clip), 3.0, 10.0)
    assert 3.5 <= start <= 4.6


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not here",
)
def test_footage_without_a_credit_is_refused_at_the_plan(tmp_path):
    from test_explainer_render import project
    from urdido.build import main

    toml = project(tmp_path)
    shots = json.loads((tmp_path / "shots.json").read_text("utf-8"))
    shots["segments"][1]["shots"][0]["src"] = "b"
    (tmp_path / "shots.json").write_text(json.dumps(shots), encoding="utf-8")
    (tmp_path / "footage" / "src" / "a.mp4").replace(
        tmp_path / "footage" / "src" / "b.mp4"
    )
    shutil.copy(
        tmp_path / "footage" / "src" / "b.mp4", tmp_path / "footage" / "src" / "a.mp4"
    )
    with pytest.raises(DeclarationError, match="no credit for b"):
        main([str(toml), "--language", "pt-BR", "--plan"])
