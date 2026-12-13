"""UR125: a video declares itself silent, not faking a script and a takes folder."""

import json
import shutil
import subprocess

import pytest

from urdido import media
from urdido.declaration import check
from urdido.narration import Silence

NARRATION = {"script": "script.json", "takes": "narration"}


def rendered(**video):
    return {
        "video": {"name": "walk", "languages": {"en": "eng"}, **video},
        "source": {"kind": "rendered", "picture": "p.mp4", "timeline": "t.json"},
    }


def test_a_silent_video_needs_no_narration_and_must_not_declare_one():
    assert check(rendered(silent=True)) == []
    assert check(rendered()) == [
        "video.toml: a rendered source needs a [narration] table"
    ]
    assert check({**rendered(silent=True), "narration": NARRATION}) == [
        "video.toml [video]: a silent video declares no [narration]; "
        "drop silent or the [narration] table"
    ]


def test_only_a_kind_without_narrated_parts_can_be_silent():
    chaptered = {
        "video": {"name": "x", "languages": {"en": "eng"}, "silent": True},
        "source": {
            "kind": "chaptered",
            "folder": "s",
            "recording": "s.webm",
            "chapters": 1,
        },
        "cards": {"declaration": "cards.json"},
    }
    assert check(chaptered) == []
    explainer = {
        "video": {"name": "x", "languages": {"en": "eng"}, "silent": True},
        "source": {"kind": "explainer", "shots": "shots.json"},
    }
    assert check(explainer) == [
        "video.toml [video]: an explainer source is narrated; "
        "silent is for chaptered and rendered"
    ]
    assert any(
        "is a boolean" in p or "boolean" in p for p in check(rendered(silent="yes"))
    )


def test_silence_places_no_take():
    assert Silence().takes("chapter-1", ["en"]) == [] and Silence().lines == {}


def declared(tmp_path, timeline):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         "testsrc=s=320x240:d=3:r=30", "-pix_fmt", "yuv420p", str(tmp_path / "p.mp4")],
        check=True,
    )  # fmt: skip
    (tmp_path / "t.json").write_text(json.dumps(timeline), encoding="utf-8")
    toml = tmp_path / "video.toml"
    toml.write_text(
        '[video]\nname = "walk"\nlanguages = { en = "eng" }\nsilent = true\n'
        '[source]\nkind = "rendered"\npicture = "p.mp4"\n'
        'timeline = "t.json"\nfps = 30\n',
        encoding="utf-8",
    )
    return toml


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_a_silent_rendered_video_has_no_audio_stream(tmp_path):
    from urdido.build import make

    toml = declared(tmp_path, {"length": 3.0})
    assert make(toml, "en") == 0
    built = list(tmp_path.rglob("walk.en.mp4"))
    assert len(built) == 1 and not media.has_audio(str(built[0]))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_a_silent_timeline_that_places_a_take_is_refused(tmp_path):
    from urdido.build import make
    from urdido.errors import DeclarationError

    toml = declared(tmp_path, {"length": 3.0, "takes": [{"take": "intro", "at": 0}]})
    with pytest.raises(DeclarationError, match="a silent video places no take"):
        make(toml, "en", plan=True)
