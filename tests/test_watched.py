"""UR138: a watched ffmpeg says how far it got and is stopped once it stops moving."""

import subprocess
import sys

import pytest

from urdido import media
from urdido.errors import Refused

MOVING = """
import time
for n in range(1, 4):
    print(f"out_time_us={n * 1000000}", flush=True)
    time.sleep(0.4)
print("progress=end", flush=True)
"""

STUCK = """
import time
print("out_time_us=N/A", flush=True)
print("out_time_us=2500000", flush=True)
time.sleep(60)
"""


def fake(monkeypatch, code):
    monkeypatch.setattr(media, "_command", lambda args: [sys.executable, "-c", code])


def test_a_run_that_moves_says_how_far_it_got(monkeypatch):
    fake(monkeypatch, MOVING)
    monkeypatch.setattr(media, "SAY_EVERY", 0.0)
    said = []
    media.ffmpeg_watched(["out.mp4"], "picture", 3.0, stall=5, say=said.append)
    assert said
    assert all(line.startswith("picture: ") and "of 3 s" in line for line in said)


def test_a_run_that_stops_moving_is_killed_and_refused_by_name(monkeypatch):
    fake(monkeypatch, STUCK)
    with pytest.raises(Refused, match=r"picture: .*out\.mp4.* stopped at 2\.5 of 9\.0"):
        media.ffmpeg_watched(["out.mp4"], "picture", 9.0, stall=1.5, say=print)


def test_a_failed_run_raises_as_ffmpeg_does(monkeypatch):
    fake(monkeypatch, "raise SystemExit(3)")
    with pytest.raises(subprocess.CalledProcessError):
        media.ffmpeg_watched(["out.mp4"], "picture", 1.0, stall=5, say=print)
