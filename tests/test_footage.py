"""UR93: a footage file's shots, black and still stretches, measured once."""

import shutil
import subprocess

import pytest

from urdido import footage

LOG = """\
  Duration: 00:00:12.00, start: 0.000000, bitrate: 1 kb/s
[blackdetect @ 0x1] black_start:0 black_end:1.5 black_duration:1.5
[freezedetect @ 0x2] lavfi.freezedetect.freeze_start: 1.5
[freezedetect @ 0x2] lavfi.freezedetect.freeze_end: 3.0
[Parsed_showinfo_3 @ 0x3] n:   0 pts:  45 pts_time:1.5 duration: 1
[Parsed_showinfo_3 @ 0x3] n:   1 pts:  48 pts_time:1.6 duration: 1
[Parsed_showinfo_3 @ 0x3] n:   2 pts:  90 pts_time:3 duration: 1
[Parsed_showinfo_3 @ 0x3] n:   3 pts: 240 pts_time:8 duration: 1
"""


def test_an_ffmpeg_log_reads_as_shots_and_spans():
    found = footage.read(LOG, "abc")
    assert found["length"] == 12.0
    # 1.6 s is a cut too close to the one before it, a flash, not a shot.
    assert [(s["start"], s["end"]) for s in found["shots"]] == [
        (0.0, 1.5),
        (1.5, 3.0),
        (3.0, 8.0),
        (8.0, 12.0),
    ]
    assert found["black"] == [[0.0, 1.5]]
    assert found["still"] == [[1.5, 3.0]]


def test_the_index_is_kept_beside_the_file_and_measured_again_when_it_changes(
    tmp_path, monkeypatch
):
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"one")
    calls = []

    def measured(file):
        calls.append(file)
        return LOG

    monkeypatch.setattr(footage, "measured", measured)
    first = footage.index(clip)
    assert footage.index(clip) == first and len(calls) == 1
    assert footage.beside(clip).is_file()
    assert footage.bad(clip) == [(0.0, 3.0)]
    clip.write_bytes(b"two")  # the store replaced the trailer
    assert footage.index(clip)["sha256"] != first["sha256"] and len(calls) == 2


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not here")
def test_a_real_file_is_indexed(tmp_path):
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
            "color=black:size=160x120:rate=25:duration=2",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=160x120:rate=25:duration=3",
            "-f",
            "lavfi",
            "-i",
            "color=blue:size=160x120:rate=25:duration=3",
            "-filter_complex",
            "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p",
            str(clip),
        ],
        check=True,
    )
    assert footage.main([str(clip)]) == 0
    found = footage.index(clip)
    assert found["length"] == pytest.approx(8.0, abs=0.1)
    assert found["black"] and found["black"][0][0] == 0.0
    starts = [s["start"] for s in found["shots"]]
    assert any(abs(t - 2.0) < 0.2 for t in starts)
    assert any(abs(t - 5.0) < 0.2 for t in starts)
