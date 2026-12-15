"""A scene's vertical cut follows what the recording clicked (UR135)."""

import shutil
import subprocess

import pytest

from urdido.assemble.scenes import EASE, follow_x
from urdido.sources import RecordingRefused
from urdido.sources.model import Box, Focus
from urdido.sources.scenes import focused

needs_ffmpeg = pytest.mark.skipif(
    not shutil.which("ffmpeg"), reason="ffmpeg is not on PATH"
)


def left(at: float) -> Focus:
    return Focus(at, Box(x=100, y=400, width=200, height=60))


def test_a_scene_with_no_box_to_follow_is_cut_at_its_centre():
    assert follow_x(()) is None
    assert follow_x((Focus(1.0),)) is None


def test_the_window_starts_centred_and_moves_onto_each_box_in_turn():
    x = follow_x((left(1.0), Focus(4.0)))
    assert x.startswith("clip(if(lt(t,1.000),iw/2,if(lt(t,4.000),")
    assert "200.0" in x and x.endswith("-ow/2,0,iw-ow)")


def test_cenas_json_focus_is_read_in_time_order():
    entry = {
        "scene": "chapter-2",
        "focus": [
            {"at": 5, "box": {"x": 1, "y": 2, "width": 3, "height": 4}},
            {"at": 2.5, "box": {"x": 10, "y": 20, "width": 30, "height": 40}},
            {"at": 7},
        ],
    }
    marks = focused(entry)
    assert [m.at for m in marks] == [2.5, 5.0, 7.0]
    assert marks[0].box == Box(10, 20, 30, 40) and marks[2].box is None


def test_a_focus_mark_without_a_time_is_refused():
    with pytest.raises(RecordingRefused, match="chapter-2: a focus mark needs"):
        focused({"scene": "chapter-2", "focus": [{"box": {"x": 1}}]})


def red_share(x: str | None, at: float) -> float:
    """How red a 9:16 window over a 16:9 clip, red at x 100..300, is at `at`."""
    window = f"crop=ih*1080/1920:ih:x='{x}':y=0" if x else "crop=ih*1080/1920:ih"
    run = subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=black:s=1920x1080:d=3:r=10",
            "-vf",
            f"drawbox=x=100:y=0:w=200:h=1080:color=red:t=fill,{window},scale=1:1",
            "-ss",
            str(at),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return run.stdout[0] / 255


@needs_ffmpeg
def test_the_vertical_window_keeps_the_clicked_control_in_frame():
    x = follow_x((left(1.0),))
    assert red_share(None, 2.5) < 0.05  # the centre misses the band
    assert red_share(x, 0.5) < 0.05  # before the click, still the centre
    assert red_share(x, 1.0 + EASE + 0.5) > 0.2  # after it, the band is in frame
