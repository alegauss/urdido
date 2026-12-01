"""UR93: shots described by a local vision model, and a pin that names what it wants."""

import pytest

from test_footage import LOG
from urdido import footage
from urdido.errors import Refused
from urdido.pipelines import explainer

SAID = {
    0.75: ("black screen with a studio logo", ""),
    2.25: ("a rating card", "PEGI 16"),
    5.5: ("a large red monster stands over the player, low angle", ""),
    10.0: ("the store page with the price", "R$ 49,90"),
}


@pytest.fixture
def clip(tmp_path, monkeypatch):
    file = tmp_path / "footage" / "dolmen.mp4"
    file.parent.mkdir()
    file.write_bytes(b"trailer")
    monkeypatch.setattr(footage, "measured", lambda file: LOG)
    return file


def asking(calls):
    def ask(root, video, seconds):
        calls.append(("picture.shows", video, list(seconds)))
        frames = [
            {"at": at, "shows": SAID[at][0], "text": SAID[at][1]}
            for at in seconds
            if at in SAID
        ]
        return {"frames": frames, "unread": []}

    return ask


def test_each_shot_gets_a_key_frame_and_a_description_asked_once(clip, tmp_path):
    calls = []
    found = footage.describe(clip, tmp_path, asking(calls))
    assert calls == [("picture.shows", "footage/dolmen.mp4", [0.75, 2.25, 5.5, 10.0])]
    shot = found["shots"][2]
    assert shot["key"] == 5.5
    assert shot["shows"].startswith("a large red monster")
    assert footage.describe(clip, tmp_path, asking(calls)) == found
    assert len(calls) == 1  # kept in the index beside the file
    assert footage.index(clip)["shots"][1]["text"] == "PEGI 16"


def test_the_shot_that_shows_the_phrase_is_found(clip, tmp_path):
    shot = footage.find(clip, "the big monsters", tmp_path, asking([]))
    assert (shot["start"], shot["end"]) == (3.0, 8.0)
    assert footage.find(clip, "a rating card", tmp_path, asking([]))["start"] == 1.5
    # the store page with the price is the clip's closing card (UR96): never found
    with pytest.raises(Refused, match="no shot shows 'the price'"):
        footage.find(clip, "the price", tmp_path, asking([]))
    # "the" is in two descriptions and says nothing; a dragon is in none.
    with pytest.raises(Refused, match="no shot shows 'the dragon'"):
        footage.find(clip, "the dragon", tmp_path, asking([]))


def test_a_phrase_no_shot_shows_is_refused_with_what_the_shots_show(clip, tmp_path):
    with pytest.raises(Refused, match="no shot shows 'a dragon'.*rating card"):
        footage.find(clip, "a dragon", tmp_path, asking([]))


def test_footage_outside_the_project_is_refused(clip, tmp_path):
    with pytest.raises(Refused, match="cannot be described"):
        footage.describe(clip, tmp_path / "elsewhere", asking([]))


def plan(shot, found):
    script = {"intro": {"en": "Look at it."}, "chapters": {}, "outro": {"en": "Bye."}}
    doc = {
        "title": "T",
        "segments": [
            {"take": "intro", "shots": [{"src": "dolmen", **shot}]},
            {"take": "outro", "shots": [{"src": "b", "at": 0}]},
        ],
    }
    words = [{"text": "Look", "start": 0.5, "end": 0.8}]
    return explainer.plan(
        script,
        doc,
        "en",
        take_file=lambda name: __file__,
        seconds=lambda path: 3.0 if str(path) == __file__ else 60.0,
        source_file=lambda src: f"{src}.mp4",
        words_of=lambda segment: words,
        find=found,
    )


def found_at(start, end=None):
    def find(path, phrase):
        return {"start": start, "end": end or start + 4, "shows": f"{phrase} here"}

    return find


def test_an_at_that_names_what_it_wants_starts_on_that_shot():
    made = plan({"at": {"find": "the big monster"}}, found_at(5.0))
    shot = made["shots"][0]
    assert shot["at"] == 5.0
    assert shot["found"] == {
        "find": "the big monster",
        "shot": [5.0, 9.0],
        "shows": "the big monster here",
    }


def test_a_moment_that_names_what_it_wants_lands_that_shot_on_the_word():
    made = plan({"moment": {"find": "the big monster"}, "word": "look"}, found_at(41.5))
    shot = made["shots"][0]
    # "Look" is said 0.5 s into the take, which starts after the lead-in.
    assert shot["moment"] == 41.5
    assert shot["at"] == pytest.approx(41.5 - (explainer.LEAD + 0.5))
    assert shot["found"]["shot"] == [41.5, 45.5]


def test_a_find_without_a_phrase_is_refused():
    from urdido.errors import DeclarationError

    with pytest.raises(DeclarationError, match='at is a second or {"find"'):
        plan({"at": {"look": "x"}}, found_at(1.0))
