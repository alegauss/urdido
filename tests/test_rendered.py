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
    shots = [
        {"src": "clip", "at": 0.5, "start": 1.0, "dur": 1.5},
        {"src": "clip", "at": 0.0, "start": 2.0, "dur": 1.0},
    ]
    media.ffmpeg_watched(
        rendered.composite(
            str(picture), 30.0, shots, 3.0, str(out), lambda src: str(clip)
        ),
        "picture",
        3.0,
    )
    assert media.seconds(str(out)) == pytest.approx(3.0, abs=0.1)
    pieces = sorted((tmp_path / "base.mp4.pieces").glob("*.mp4"))
    assert [round(media.seconds(str(p)) * 30) for p in pieces] == [30, 30, 30]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_footage_of_mixed_colour_tags_composes_whole(tmp_path, monkeypatch):
    """UR139: pieces cut from clips tagged bt709, bt470bg or not at all once made
    ffmpeg rebuild the composite's filters at each change; setpts restarted its clock
    there, the frames after it ran backwards and the picture ended early, exit 0."""

    def run(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

    tags = {
        "plain": [],
        "hd": ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc",
               "bt709", "-color_range", "tv"],
        "sd": ["-colorspace", "bt470bg", "-color_range", "tv"],
    }  # fmt: skip
    for name, flags in tags.items():
        run("-f", "lavfi", "-i", "testsrc=s=320x240:r=30:d=2", *flags,
            str(tmp_path / f"{name}.mp4"))  # fmt: skip
    picture = tmp_path / "picture.mov"
    run("-f", "lavfi", "-i", "color=c=red@0.0:s=640x360:r=30:d=6,format=rgba",
        "-c:v", "qtrle", str(picture))  # fmt: skip
    monkeypatch.setattr("urdido.footage.usable", lambda f: 2.0)
    shots = [
        {"src": name, "at": 0.0, "start": n * 1.5, "dur": 1.5}
        for n, name in enumerate(["plain", "hd", "sd", "plain"])
    ]
    out = tmp_path / "base.mp4"
    media.ffmpeg(
        rendered.composite(
            str(picture),
            30.0,
            shots,
            6.0,
            str(out),
            lambda src: str(tmp_path / f"{src}.mp4"),
            (640, 360),
        )  # fmt: skip
    )
    assert media.seconds(str(out)) == pytest.approx(6.0, abs=0.05)
    rendered.whole_picture(str(out), 6.0, 30.0)
    with pytest.raises(Refused, match="picture.*ends at 6.0 s of 9.0 s"):
        rendered.whole_picture(str(out), 9.0, 30.0)


def test_the_footage_track_is_cut_into_pieces_on_the_frame_grid():
    # UR138: a later shot lies on top where two overlap, and black fills the rest.
    shots = [
        {"src": "a", "at": 10.0, "start": 1.0, "dur": 2.0},
        {"src": "b", "at": 0.0, "start": 2.5, "dur": 1.0},
    ]
    assert rendered.pieces(shots, 4.0, 10.0) == [
        {"shot": None, "at": None, "frames": 10},
        {"shot": 0, "at": 10.0, "frames": 15},
        {"shot": 1, "at": 0.0, "frames": 10},
        {"shot": None, "at": None, "frames": 5},
    ]
    assert rendered.pieces([], 2.0, 30.0) == [{"shot": None, "at": None, "frames": 60}]
    # A shot past the end is cut at the end; adjacent spans of one shot are one piece.
    late = [{"src": "a", "at": 0.0, "start": 1.0, "dur": 5.0}]
    assert rendered.pieces(late, 2.0, 10.0)[-1] == {
        "shot": 0,
        "at": 0.0,
        "frames": 10,
    }


def test_footage_into_its_closing_card_is_refused(monkeypatch):
    monkeypatch.setattr("urdido.footage.usable", lambda f: 10.0)
    shots = [{"src": "dolmen", "at": 8.0, "start": 0.0, "dur": 4.0}]
    with pytest.raises(Refused, match="runs 2.00 s into its closing card"):
        rendered.composite("p.mov", 30.0, shots, 4.0, "out.mp4", lambda s: f"{s}.mp4")


def test_a_span_keeps_its_clip_sound_only_where_it_says(tmp_path):
    timeline = {
        "footage": [
            {"src": "a.mp4", "at": 0.0, "length": 2.0},
            {"src": "b.mp4", "at": 2.0, "length": 2.0, "sound": True},
            {"src": "c.mp4", "at": 4.0, "length": 2.0, "sound": -6},
            {"src": "d.mp4", "at": 6.0, "length": 2.0, "sound": False},
        ],
        "sounds": [{"file": "hit.wav", "at": 5.0, "gain": -3}],
    }
    made = rendered.plan(timeline, 10.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 1.5)
    assert [s.get("sound") for s in made["shots"]] == [None, 0.0, -6.0, None]
    assert made["sounds"] == [
        {"file": "hit.wav", "at": 5.0, "from": 0.0, "length": 1.5, "gain": -3.0}
    ]
    sounds = rendered.sounds_of(made, lambda p: f"/v/{p}", audible=lambda f: True)
    assert [(s.file, s.at, s.length, s.gain_db) for s in sounds] == [
        ("/v/b.mp4", 2.0, 2.0, 0.0),
        ("/v/c.mp4", 4.0, 2.0, -6.0),
        ("/v/hit.wav", 5.0, 1.5, -3.0),
    ]


def test_a_sound_the_picture_cannot_hold_is_refused(tmp_path):
    late = {"sounds": [{"file": "hit.wav", "at": 9.0}]}
    with pytest.raises(Refused, match="runs 0.50 s past the picture's end"):
        rendered.plan(late, 10.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 1.5)
    loud = {"footage": [{"src": "a.mp4", "at": 0, "length": 1, "sound": "loud"}]}
    with pytest.raises(DeclarationError, match="say true, false or a gain in dB"):
        rendered.plan(loud, 10.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 1.5)
    with pytest.raises(DeclarationError, match="needs a file and an at"):
        rendered.plan(
            {"sounds": [{"at": 1}]}, 10.0, 30.0, takes(tmp_path), "pt-BR", len
        )
    mute = {"shots": [{"src": "a.mp4", "at": 0, "start": 0, "dur": 1, "sound": 0.0}]}
    with pytest.raises(Refused, match="a.mp4 has no sound"):
        rendered.sounds_of(mute, str, audible=lambda f: False)


def _mean_db(file, start, length):
    log = subprocess.run(
        ["ffmpeg", "-v", "info", "-ss", str(start), "-t", str(length), "-i", str(file),
         "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr  # fmt: skip
    return float(log.split("mean_volume:")[1].split("dB")[0])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_the_clip_sound_plays_under_its_span_in_the_mix(tmp_path):
    clip = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x240:d=4",
         "-f", "lavfi", "-i", "sine=f=440:d=4", "-shortest", str(clip)],
        check=True,
    )  # fmt: skip
    assert media.has_audio(str(clip))
    made = {"shots": [{"src": "clip", "at": 0.5, "start": 2.0, "dur": 2.0, "sound": 0}]}
    out = tmp_path / "mix.m4a"
    from urdido.audio import mix

    sounds = rendered.sounds_of(made, lambda p: str(clip))
    mix._voice_track([], 6.0, str(out), str(tmp_path), sounds=sounds)
    assert _mean_db(out, 2.3, 1.2) > _mean_db(out, 0.2, 1.2) + 30  # silent before it


def test_the_bed_knows_where_footage_sounds(tmp_path):
    """UR131: the spans with their clip's sound are where the bed ducks to footage."""
    timeline = {
        "footage": [
            {"src": "a.mp4", "at": 0.0, "length": 2.0},
            {"src": "b.mp4", "at": 2.0, "length": 3.0, "sound": True},
        ]
    }
    made = rendered.plan(timeline, 10.0, 30.0, takes(tmp_path), "pt-BR", lambda f: 1.5)
    assert [(t.at, t.length) for t in rendered.sounding_spans(made)] == [(2.0, 3.0)]
    decl = {
        "video": {"name": "v", "languages": {"en": "eng"}},
        "source": {"kind": "rendered", "picture": "p.mov", "timeline": "t.json"},
    }
    assert not any("footage" in p for p in check({**decl, "music": {"footage": 0}}))
    assert any("footage" in p for p in check({**decl, "music": {"footage": "off"}}))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_the_bed_is_gone_under_footage_that_sounds_in_the_mix(tmp_path):
    """UR131: `[music] footage = 0` silences the bed under a sounding span."""
    from urdido.audio import mix

    bed = tmp_path / "bed.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=12",
         str(bed)],
        check=True,
    )  # fmt: skip
    out = tmp_path / "mix.m4a"
    mix._voice_track(
        [], 12.0, str(out), str(tmp_path), bed=mix.Bed(str(bed)),
        duck=mix.Duck(0.4, 0.2, 0.4, footage=0.0), trim_db=0.0,
        sounding=[mix.Take("trailer", 5.0, 3.0)],
    )  # fmt: skip
    assert _mean_db(out, 6.0, 1.0) < _mean_db(out, 2.5, 1.0) - 30


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_a_vertical_picture_is_composed_at_its_declared_frame(tmp_path, monkeypatch):
    """UR132: the cut takes `[video] frame`, not the explainer's 1920x1080."""

    def run(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

    clip = tmp_path / "clip.mp4"
    run("-f", "lavfi", "-i", "testsrc=s=320x240:r=30:d=4", str(clip))
    picture = tmp_path / "picture.mov"
    run("-f", "lavfi", "-i", "color=c=red@0.0:s=540x960:r=30:d=2,format=rgba",
        "-c:v", "qtrle", str(picture))  # fmt: skip
    monkeypatch.setattr("urdido.footage.usable", lambda f: 4.0)
    out = tmp_path / "base.mp4"
    shots = [{"src": "clip", "at": 0.0, "start": 0.0, "dur": 1.0}]
    args = rendered.composite(
        str(picture), 30.0, shots, 2.0, str(out), lambda s: str(clip), (1080, 1920)
    )
    media.ffmpeg(args)
    assert media.size(str(out)) == (1080, 1920)
    assert rendered.picture_size(str(picture)) == (540, 960)


def test_a_picture_of_another_shape_than_the_frame_is_refused(tmp_path):
    """UR132: scaled when it has the frame's shape, refused rather than stretched."""
    rendered.fits_frame("p.mov", (1280, 720), (1920, 1080))
    rendered.fits_frame("p.mov", (540, 960), (1080, 1920))
    with pytest.raises(Refused, match="1080x1920, not the shape of \\[video\\] frame"):
        rendered.fits_frame("p.mov", (1080, 1920), (1920, 1080))
    (tmp_path / "f00001.png").write_bytes(b"png")
    seen = []
    pattern = str(tmp_path / "f%05d.png")
    assert rendered.picture_size(pattern, lambda f: seen.append(f) or (10, 20)) == (
        10,
        20,
    )
    assert seen == [str(tmp_path / "f00001.png")]
    with pytest.raises(Refused, match="names no frame"):
        rendered.picture_size(str(tmp_path / "g%05d.png"), lambda f: (1, 1))
