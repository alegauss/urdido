"""UR78: a drawn presenter whose mouth follows the narration's loudness."""

import json
import shutil
import subprocess

import pytest

from urdido import presenter
from urdido.declaration import check
from urdido.errors import DeclarationError


def sprites(folder, pose="neutral"):
    from PIL import Image

    folder.mkdir(parents=True, exist_ok=True)
    for n, mouth in enumerate(presenter.MOUTHS):
        image = Image.new("RGBA", (200, 300), (0, 0, 0, 0))
        image.paste((40 * n, 200, 80, 255), (60, 200, 140, 230 + 20 * n))
        image.save(folder / f"{pose}-{mouth}.png")
    return folder


def test_a_sprite_set_lacking_a_mouth_is_refused_by_name(tmp_path):
    folder = sprites(tmp_path / "capi")
    (folder / "neutral-half.png").unlink()
    with pytest.raises(DeclarationError, match="has no neutral-half.png"):
        presenter.declared({"sprites": "capi"}, lambda p: tmp_path / p)


def test_the_mouth_follows_each_take_and_is_closed_between_lines(tmp_path):
    shown = presenter.Presenter(tmp_path)
    loud = {"a.mp3": [-60.0, -30.0, -20.0, -20.0], "b.mp3": [-20.0]}
    takes = [{"at": 0.0, "file": "a.mp3"}, {"at": 1.0, "file": "b.mp3"}]
    found = presenter.spans(takes, 1.2, shown, level_of=lambda f: loud[f])
    assert [state for state, _ in found] == [
        "closed",
        "half",
        "open",
        "closed",
        "open",
        "closed",
    ]
    assert sum(s for _, s in found) == pytest.approx(18 * presenter.WINDOW)


def test_the_sequence_lists_each_span_with_its_sprite(tmp_path):
    shown = presenter.Presenter(tmp_path / "capi")
    listing = presenter.sequence(
        [("closed", 0.5), ("open", 0.2)], shown, tmp_path / "p.ffconcat"
    )
    text = listing.read_text("utf-8")
    assert text.startswith("ffconcat version 1.0")
    assert "neutral-open.png'\nduration 0.2000" in text
    assert text.rstrip().endswith("neutral-open.png'")


def test_the_presenter_table_is_declared():
    decl = {
        "video": {"name": "v", "languages": {"en": "eng"}},
        "presenter": {"sprites": "hosts/capi", "height": 420, "corner": "bottom-left"},
    }
    assert check(decl) == []
    assert any("sprites" in p for p in check({**decl, "presenter": {"height": 1}}))


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not here",
)
def test_the_presenter_is_laid_over_the_picture(tmp_path):
    pytest.importorskip("PIL")
    sprites(tmp_path / "capi")
    take = tmp_path / "line.wav"
    video = tmp_path / "picture.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=220:duration=1",
            str(take),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=blue:size=640x360:rate=30:duration=2",
            "-pix_fmt",
            "yuv420p",
            str(video),
        ],
        check=True,
    )
    shown = presenter.declared({"sprites": "capi"}, lambda p: tmp_path / p)
    out = presenter.overlay(
        str(video), [{"at": 0.5, "file": str(take)}], shown, tmp_path, "x264", 360, 2.0
    )
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=width",
            "-of",
            "json",
            out,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(probe.stdout)
    assert data["streams"][0]["width"] == 640
    assert float(data["format"]["duration"]) == pytest.approx(2.0, abs=0.1)
