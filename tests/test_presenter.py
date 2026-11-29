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


def names(found):
    return [s.name if s else None for s, _ in found]


def test_the_mouth_follows_each_take_and_is_closed_between_lines(tmp_path):
    shown = presenter.Presenter(tmp_path)
    loud = {"a.mp3": [-60.0, -30.0, -20.0, -20.0], "b.mp3": [-20.0]}
    takes = [{"at": 0.0, "file": "a.mp3"}, {"at": 1.0, "file": "b.mp3"}]
    found = presenter.spans(takes, 1.2, shown, level_of=lambda f: loud[f])
    assert names(found) == [
        "neutral-closed.png",
        "neutral-half.png",
        "neutral-open.png",
        "neutral-closed.png",
        "neutral-open.png",
        "neutral-closed.png",
    ]
    assert sum(s for _, s in found) == pytest.approx(18 * presenter.WINDOW)


def test_a_line_takes_the_pose_its_presenter_names_for_it(tmp_path):
    shown = presenter.Presenter(tmp_path, poses={"chapter-1": "pointing"})
    takes = [
        {"at": 0.0, "file": "en/intro.mp3"},
        {"at": 0.4, "file": "en/chapter-1.mp3"},
    ]
    found = presenter.spans(takes, 0.6, shown, level_of=lambda f: [-20.0])
    assert names(found)[:3] == [
        "neutral-open.png",
        "neutral-closed.png",
        "pointing-open.png",
    ]


def test_a_duel_shows_the_host_who_reads_and_hides_the_other(tmp_path):
    script = {"read_by": {"chapter-1": "tuki"}}
    capi = presenter.Presenter(tmp_path / "capi")
    tuki = presenter.Presenter(tmp_path / "tuki", speaker="tuki")
    takes = [{"at": 0.0, "file": "intro.mp3"}, {"at": 1.0, "file": "chapter-1.mp3"}]
    quiet = lambda f: [-90.0]  # noqa: E731
    on_capi = presenter.spans(takes, 2.0, capi, quiet, script, {"tuki"})
    on_tuki = presenter.spans(takes, 2.0, tuki, quiet, script, {"tuki"})
    assert names(on_capi) == ["neutral-closed.png", None]
    assert names(on_tuki) == [None, "neutral-closed.png"]
    assert on_capi[0][1] == pytest.approx(1.0, abs=presenter.WINDOW)


def test_a_pose_lacking_a_mouth_and_each_speaker_presenter_are_checked(tmp_path):
    sprites(tmp_path / "capi")
    sprites(tmp_path / "tuki")
    with pytest.raises(DeclarationError, match="has no pointing-closed.png"):
        presenter.declared(
            {"sprites": "capi", "poses": {"chapter-1": "pointing"}},
            lambda p: tmp_path / p,
        )
    found = presenter.declared(
        {"sprites": "capi", "by_speaker": {"tuki": {"sprites": "tuki"}}},
        lambda p: tmp_path / p,
    )
    assert [p.speaker for p in found] == [None, "tuki"]


def test_the_sequence_lists_each_span_and_a_blank_where_hidden(tmp_path):
    capi = tmp_path / "capi"
    listing = presenter.sequence(
        [(capi / "neutral-closed.png", 0.5), (None, 0.2)], tmp_path / "p.ffconcat"
    )
    text = listing.read_text("utf-8")
    assert text.startswith("ffconcat version 1.0")
    assert "presenter-blank.png'\nduration 0.2000" in text
    assert (tmp_path / "presenter-blank.png").read_bytes().startswith(b"\x89PNG")


def test_the_presenter_table_is_declared():
    decl = {
        "video": {"name": "v", "languages": {"en": "eng"}},
        "presenter": {
            "sprites": "hosts/capi",
            "height": 420,
            "corner": "bottom-left",
            "poses": {"chapter-2": "pointing"},
            "by_speaker": {"tuki": {"sprites": "hosts/tuki"}},
        },
    }
    assert check(decl) == []
    bad = {**decl, "presenter": {"by_speaker": {"tuki": {"height": 1}}}}
    assert any("sprites" in p for p in check(bad))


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
