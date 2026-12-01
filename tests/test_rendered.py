"""UR98: a picture rendered elsewhere, finished by urdido."""

import shutil
import subprocess
from types import SimpleNamespace

import pytest

from urdido import media
from urdido.declaration import check
from urdido.errors import DeclarationError, Refused
from urdido.pipelines import kinds, rendered


def takes(tmp_path, names=("intro", "outro")):
    lines = {name: {"pt-BR": f"Linha {name}."} for name in names}
    for name in names:
        (tmp_path / f"{name}.mp3").write_bytes(b"take")
    return SimpleNamespace(
        lines=lines, take_file=lambda language, name: tmp_path / f"{name}.mp3"
    )


def test_the_timeline_becomes_a_plan_the_finishing_reads(tmp_path):
    timeline = {
        "takes": [{"take": "outro", "at": 50.0}, {"take": "intro", "at": 0.4}],
        "footage": [
            {"src": "footage/src/dolmen.mp4", "at": 3.0, "from": 12.0, "length": 6.0}
        ],
        "chapters": [{"at": 0, "title": {"pt-BR": "Abertura"}}],
        "length": 64.0,
    }
    made = rendered.plan(timeline, 64.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 4.0)
    assert [s["take"] for s in made["segments"]] == ["intro", "outro"]  # in time order
    assert made["segments"][0]["voice_at"] == 0.4
    assert made["segments"][0]["text"] == "Linha intro."
    assert made["shots"] == [
        {"src": "footage/src/dolmen.mp4", "at": 12.0, "start": 3.0, "dur": 6.0}
    ]
    assert rendered.chapter_lines(made["chapters"], "pt-BR") == ["0:00 Abertura"]


def test_a_timeline_that_disagrees_with_its_picture_is_refused(tmp_path):
    with pytest.raises(Refused, match="says 64 s and the picture lasts 60"):
        rendered.plan({"length": 64.0}, 60.0, 30.0, takes(tmp_path), "pt-BR", len)
    rendered.plan({"length": 60.02}, 60.0, 30.0, takes(tmp_path), "pt-BR", len)
    late = {"takes": [{"take": "outro", "at": 58.0}]}
    with pytest.raises(Refused, match="runs 2.00 s past the picture's end"):
        rendered.plan(late, 60.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 4.0)
    stray = {"takes": [{"take": "chapter-9", "at": 1.0}]}
    with pytest.raises(DeclarationError, match="no line for"):
        rendered.plan(stray, 60.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 4.0)


def test_a_frame_sequence_needs_its_rate_declared(tmp_path):
    for n in range(1, 61):
        (tmp_path / f"f{n:05d}.png").write_bytes(b"png")
    pattern = str(tmp_path / "f%05d.png")
    with pytest.raises(DeclarationError, match="declare \\[source\\] fps"):
        rendered.picture_length(pattern, None)
    assert rendered.picture_length(pattern, 30) == 2.0
    with pytest.raises(Refused, match="render it first"):
        rendered.picture_length(str(tmp_path / "missing.mov"), 30)


def test_the_kind_is_built_in_and_needs_its_picture_and_timeline():
    assert "rendered" in kinds()
    found = check(
        {
            "video": {"name": "v", "languages": {"en": "eng"}},
            "source": {"kind": "rendered", "fps": 30},
        }
    )
    assert any("needs picture" in p for p in found)
    assert any("needs timeline" in p for p in found)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_the_picture_lies_over_its_footage_at_the_frame(tmp_path, monkeypatch):
    def run(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

    clip = tmp_path / "clip.mp4"
    run("-f", "lavfi", "-i", "testsrc=s=320x240:r=30:d=4", str(clip))
    picture = tmp_path / "picture.mov"  # a transparent picture with alpha
    run(
        "-f",
        "lavfi",
        "-i",
        "color=c=red@0.0:s=640x360:r=30:d=3,format=rgba",
        "-c:v",
        "qtrle",
        str(picture),
    )
    monkeypatch.setattr("urdido.footage.usable", lambda f: 4.0)
    out = tmp_path / "base.mp4"
    shots = [{"src": "clip", "at": 0.5, "start": 1.0, "dur": 1.5}]
    media.ffmpeg(
        rendered.composite(
            str(picture), 30.0, shots, 3.0, str(out), lambda src: str(clip)
        )
    )
    assert media.seconds(str(out)) == pytest.approx(3.0, abs=0.1)


def test_footage_into_its_closing_card_is_refused(monkeypatch):
    monkeypatch.setattr("urdido.footage.usable", lambda f: 10.0)
    shots = [{"src": "dolmen", "at": 8.0, "start": 0.0, "dur": 4.0}]
    with pytest.raises(Refused, match="runs 2.00 s into its closing card"):
        rendered.composite("p.mov", 30.0, shots, 4.0, "out.mp4", lambda s: f"{s}.mp4")
