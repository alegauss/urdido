"""UR96: where a clip's closing card starts, so no loop or shot plays it."""

import json

import pytest

from urdido import footage
from urdido.errors import Refused


def index(length, cuts=(), black=(), still=(), said=None):
    shots, edges = [], [0.0, *cuts, length]
    for a, b in zip(edges, edges[1:], strict=False):
        shot = {"start": a, "end": b}
        if said and a in said:
            shot["shows"] = said[a]
        shots.append(shot)
    return {
        "length": length,
        "shots": shots,
        "black": list(black),
        "still": list(still),
    }


def test_a_scene_guess_is_shown_but_never_cuts_by_itself(tmp_path):
    guessed = {**index(80.0, cuts=[30.0, 68.9]), "end": {"at": 68.9, "by": "scene"}}
    assert footage.trusted_end(guessed) is None
    assert footage.trusted_end({**guessed, "end": {"at": 68.9, "by": "eye"}}) == 68.9


def test_the_last_cut_in_the_window_is_a_hint():
    # Raider Kid: the card starts at its last cut, 68.9 s of 80
    assert footage.closing(index(80.0, cuts=[30.0, 68.9, 78.0])) == {
        "at": 68.9,
        "by": "scene",
    }
    # a cut 2 s from the end is the card's fade out, not its start
    assert footage.closing(index(80.0, cuts=[30.0, 78.5])) is None
    # a black frame counts as a change too
    found = footage.closing(index(60.0, cuts=[10.0], black=[[50.2, 50.6]]))
    assert found == {"at": 50.2, "by": "scene"}


def test_a_still_that_holds_to_the_end_outranks_a_cut():
    found = footage.closing(index(80.0, cuts=[70.0], still=[[74.0, 80.0]]))
    assert found == {"at": 74.0, "by": "still"}


def test_a_described_card_outranks_the_rest():
    said = {
        60.0: "the game's logo over a starry sky",
        72.0: "store badges and a wishlist now button",
    }
    found = footage.closing(
        index(80.0, cuts=[30.0, 60.0, 72.0], still=[[76.0, 80.0]], said=said)
    )
    assert found == {"at": 60.0, "by": "described"}


@pytest.fixture
def clip(tmp_path, monkeypatch):
    from test_footage import LOG

    file = tmp_path / "trailer.mp4"
    file.write_bytes(b"one")
    monkeypatch.setattr(footage, "measured", lambda f: LOG)
    return file


def test_an_index_from_before_the_card_is_measured_again(clip):
    footage.beside(clip).write_text(
        json.dumps({"sha256": footage.index(clip)["sha256"], "shots": []}),
        encoding="utf-8",
    )
    found = footage.index(clip)
    assert found["version"] == footage.VERSION and "end" in found


def test_a_card_confirmed_by_eye_is_kept_and_stops_every_use(clip):
    footage.confirm(clip, 9.0)
    kept = json.loads(footage.beside(clip).read_text("utf-8"))
    kept["version"] = 1  # an older shape is measured again...
    footage.beside(clip).write_text(json.dumps(kept), encoding="utf-8")
    assert footage.index(clip)["end"] == {"at": 9.0, "by": "eye"}  # ...keeping the eye
    assert footage.usable(clip) == 9.0
    assert footage.bad(clip)[-1] == (9.0, 12.0)
    footage.confirm(clip, None)  # seen to have none
    assert footage.end_of(clip) is None and footage.usable(clip) == 12.0
    with pytest.raises(Refused, match="not inside"):
        footage.confirm(clip, 30.0)


def test_a_find_never_lands_on_the_card(clip, tmp_path):
    said = {"at": 0, "shows": "the monster logo", "text": ""}

    def ask(root, video, seconds):
        return {"frames": [{**said, "at": at} for at in seconds]}

    footage.confirm(clip, 8.0)
    shot = footage.find(clip, "the monster", tmp_path, ask)
    assert shot["start"] < 8.0


def test_a_looped_clip_stops_before_its_card(tmp_path, monkeypatch):
    from urdido.assemble import video as assemble

    calls = []
    monkeypatch.setattr(assemble.mediamod, "ffmpeg", lambda args: calls.append(args))
    monkeypatch.setattr(footage, "end_of", lambda file: 6.0)
    fake = assemble.FullVideo.__new__(assemble.FullVideo)
    fake.part = lambda name: str(tmp_path / name)
    fake.frame = type("F", (), {"width": 1920, "height": 1080})()
    fake.media = type("M", (), {"video_codec": staticmethod(lambda q: [])})()
    fake.footage_shot("clip.mp4", 10.0, "shot.mp4")
    args = calls[0]
    assert args[:2] == ["-f", "concat"]
    listing = (tmp_path / "shot.loop.txt").read_text("utf-8")
    assert listing.count("outpoint 6") == 3  # 2 s to 6 s, three passes cover 10 s
    assert "inpoint 2" in listing
