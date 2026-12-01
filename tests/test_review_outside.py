"""UR97: urdido's finished-cut checks on an MP4 another tool rendered."""

import json

from test_endings import tone
from urdido import prosody, reviewcut

LOG = """\
  Duration: 00:00:20.00, start: 0.000000, bitrate: 1 kb/s
[freezedetect @ 0x2] lavfi.freezedetect.freeze_start: 10.0
[freezedetect @ 0x2] lavfi.freezedetect.freeze_end: 14.5
"""


def seams(level=None, frames=None):
    """The measures that need ffmpeg, answered as a rendered file would."""
    grey = [bytes([10]) * 4]
    return {
        "picture": {
            "measure": lambda file: LOG,
            "scan": lambda file: (frames or grey * 30, 30.0),
            "loud": lambda file: level or {"input_i": "-14.2", "input_tp": "-1.5"},
        },
        "pieces": {"end_of": lambda source: 30.0 if "dolmen" in source else None},
    }


def test_the_mp4_alone_is_checked_and_the_rest_named_as_skipped(tmp_path):
    cut = tmp_path / "show.mp4"
    cut.write_bytes(b"mp4")
    found = reviewcut.review(cut, {}, **seams({"input_i": "-18.0", "input_tp": "-0.2"}))
    checks = [row["check"] for row in found["findings"]]
    assert checks == ["held still", "loudness", "true peak"]
    assert found["findings"][0]["at"] == 10.0
    assert set(found["skipped"]) == {"repeated footage, closing card", "cut ending"}


def test_a_flash_is_found(tmp_path):
    dark, white = bytes([10]) * 4, bytes([250]) * 4
    frames = [dark] * 10 + [white] + [dark] * 10
    found = reviewcut.picture(tmp_path / "x.mp4", **seams(frames=frames)["picture"])
    assert [row["check"] for row in found][:1] == ["flash"]


def test_footage_shown_twice_and_a_closing_card_are_found(tmp_path):
    dolmen = tmp_path / "dolmen.mp4"
    dolmen.write_bytes(b"trailer")
    segments = [
        {"at": 0.0, "length": 8.0, "source": str(dolmen), "from": 10.0},
        {"at": 8.0, "length": 6.0, "source": str(dolmen), "from": 14.0},
        {"at": 14.0, "length": 6.0, "source": str(dolmen), "from": 27.0},
    ]
    found = reviewcut.pieces(segments, **seams()["pieces"])
    assert [(r["check"], r["at"]) for r in found] == [
        ("repeated footage", 8.0),
        ("closing card", 17.0),  # the card at 30 s shows 3 s into the piece at 14
    ]
    assert "14-18 s, shown at 0 s already" in found[0]["what"]


def test_a_take_whose_last_word_is_cut_is_found(tmp_path, monkeypatch):
    take = tmp_path / "intro.mp3"
    take.write_bytes(b"take")
    monkeypatch.setattr(prosody, "samples", lambda f: tone([(0.5, 1.08)]))
    words = [{"text": "anos", "start": 0.5, "end": 0.9},
             {"text": "noventa", "start": 1.0, "end": 1.05}]  # fmt: skip
    found = reviewcut.voices(
        [{"file": str(take), "text": "Anos noventa.", "at": 12.0, "words": words}]
    )
    assert found[0]["check"] == "cut ending" and found[0]["at"] == 12.5


def test_the_sheet_has_a_frame_at_each_piece_and_finding(tmp_path):
    cut = tmp_path / "show.mp4"
    cut.write_bytes(b"mp4")
    found = reviewcut.review(
        cut,
        {"segments": [{"at": 0.0, "length": 20.0, "source": "none.mp4", "from": 0}]},
        **seams(),
    )
    shot = []
    page = reviewcut.sheet(cut, found, frame=lambda at, image: shot.append(at))
    assert shot == [0.0, 10.0]  # the piece's start, then the held still
    text = page.read_text("utf-8")
    assert "held still" in text and 'href="#s10.00"' in text
    kept = json.loads((tmp_path / "show.mp4.review.json").read_text("utf-8"))
    assert kept["ran"] == ["picture", "segments"]
