"""UR127: card lengths are declared, and a full cut is held to a length budget."""

import dataclasses
from types import SimpleNamespace

import pytest

from urdido.assemble.clip import ClipVideo
from urdido.assemble.scenes import ScenesVideo
from urdido.assemble.video import FullVideo
from urdido.declaration import CARD_LENGTHS, card_lengths, check
from urdido.errors import Refused
from urdido.project import Project

CARDS = {"declaration": "cards.json", "seconds": 1.5, "title": 2, "closing": 3}


def test_each_declared_length_sets_a_field_its_assembler_has():
    full = {f.name for f in dataclasses.fields(FullVideo)}
    scenes = {f.name for f in dataclasses.fields(ScenesVideo)}
    for fields in CARD_LENGTHS.values():
        assert all(f in full | scenes for f in fields)
    assert {"card_seconds", "closing_seconds"} <= {
        f.name for f in dataclasses.fields(ClipVideo)
    }


def test_the_declared_lengths_reach_only_the_fields_asked_for():
    decl = {"cards": CARDS}
    assert card_lengths(decl, ("card_seconds", "closing_seconds")) == {
        "card_seconds": 1.5,
        "closing_seconds": 3.0,
    }
    assert card_lengths(decl, ("title_seconds", "final_seconds")) == {
        "title_seconds": 2.0,
        "final_seconds": 3.0,
    }
    assert card_lengths({"cards": {"declaration": "c"}}, ("card_seconds",)) == {}


def video(**extra):
    return {
        "video": {"name": "x", "languages": {"en": "eng"}, **extra},
        "source": {"kind": "explainer", "shots": "shots.json"},
        "narration": {"script": "s.json", "takes": "n"},
    }


def test_a_length_that_is_not_seconds_over_0_is_refused():
    assert check({**video(max_seconds=60), "cards": CARDS}) == []
    assert check({**video(), "cards": {**CARDS, "closing": 0}}) == [
        "video.toml [cards]: closing is 0; give it seconds above 0"
    ]
    assert check(video(max_seconds=-1)) == [
        "video.toml [video]: max_seconds is -1; give it seconds above 0"
    ]
    assert any("closing" in p for p in check({**video(), "cards": {"closing": "3"}}))


def budget(seconds):
    return SimpleNamespace(name="walk", decl={"video": {"max_seconds": seconds}})


PLAN = {
    "total": 63.4,
    "pieces": [
        {"file": "parts/card-0.mp4", "length": 3.0},
        {"file": "parts/chapter-1.mp4", "length": 40.4},
        {"file": "parts/card-5.mp4", "length": 8.5},
        {"file": "parts/chapter-2.mp4", "length": 11.5},
    ],
}


def test_a_plan_over_its_budget_names_how_far_and_the_longest_pieces():
    with pytest.raises(Refused) as refused:
        Project.refuse_over_budget(budget(60), PLAN)
    assert str(refused.value) == (
        "urdido build: walk runs 63.4 s, 3.4 s over [video] max_seconds = 60; "
        "the longest pieces: chapter-1.mp4 40.4 s, chapter-2.mp4 11.5 s, "
        "card-5.mp4 8.5 s; shorten a card ([cards] seconds, title, closing) or the "
        "footage"
    )
    Project.refuse_over_budget(budget(64), PLAN)
    Project.refuse_over_budget(budget(None), PLAN)
    rendered = {"length": 70.0, "segments": [{"take": "intro", "length": 4.0}]}
    with pytest.raises(Refused, match="10.0 s over .* intro 4.0 s"):
        Project.refuse_over_budget(budget(60), rendered)
