"""UR74: each dissolve the render makes reaches the Resolve copy as a transition."""

import opentimelineio as otio
import pytest

from urdido.export.resolve import transitions
from urdido.timeline import Builder


def lengths(timeline):
    return [t.duration().to_seconds() for t in timeline.video_tracks()]


def cut():
    """A card, the recording, a held card, two shots back to back, the closing card."""
    b = Builder("demo.en", "en", 1920, 1080)
    opening = b.card("card-0.png", "card-0.mp4", 3.0)
    chapter = b.chapter("story.webm", 10.0, 0, 0.0, "chapter-1.mp4", 4.0)
    held = b.card("card-1.png", "card-1.mp4", 2.0)
    first = b.shots([("a.mp4", 2.0)])[0]
    second = b.shots([("b.mp4", 2.0)])[0]
    closing = b.card("card-2.png", "card-2.mp4", 3.0)
    b.dissolve(opening, into=None, out_of=None)
    b.dissolve(chapter, into="card-1.png", out_of="card-0.png", seconds=0.5)
    b.dissolve(held, into=None, out_of=None)
    b.dissolve(first, out_of="card-1.png")
    b.dissolve(second, out_of="last-of-a.png")  # a shot after a shot, on one track
    b.dissolve(closing, out_of="last-of-b.png", seconds=0.8)
    return b.finish()


def test_each_dissolve_is_a_transition_and_every_track_keeps_its_length():
    timeline = cut()
    before = lengths(timeline)
    found = transitions(timeline)
    assert found["transitions"] == 4
    assert found["straight_cuts"] == [{"piece": "b.mp4", "end": "start"}]
    made = [
        item
        for track in timeline.video_tracks()
        for item in track
        if isinstance(item, otio.schema.Transition)
    ]
    assert len(made) == 4
    assert all(t.transition_type == "SMPTE_Dissolve" for t in made)
    assert lengths(timeline) == pytest.approx(before)
    assert timeline.metadata["videomaker"]["dissolves"]["transitions"] == 4


def test_a_transition_reaches_into_its_piece_by_the_dissolve_length():
    timeline = cut()
    transitions(timeline)
    v1, v2, _ = timeline.video_tracks()
    at = next(
        i for i, item in enumerate(v1) if getattr(item, "name", "") == "chapter-1.mp4"
    )
    fade_in, fade_out = v1[at - 1], v1[at + 1]
    assert isinstance(fade_in, otio.schema.Transition)
    assert fade_in.out_offset.to_seconds() == pytest.approx(0.5)
    assert fade_in.in_offset.to_seconds() == 0
    assert v1[at - 2].media_reference.target_url == "card-0.png"
    assert v1[at - 2].duration().to_seconds() == pytest.approx(1 / 30)
    assert fade_out.in_offset.to_seconds() == pytest.approx(0.5)
    assert v1[at + 2].media_reference.target_url == "card-1.png"
    closing = next(
        i for i, item in enumerate(v2) if getattr(item, "name", "") == "card-2.mp4"
    )
    assert v2[closing - 1].out_offset.to_seconds() == pytest.approx(0.8)


def test_the_copy_round_trips_through_the_otio_file():
    timeline = cut()
    transitions(timeline)
    again = otio.adapters.read_from_string(otio.adapters.write_to_string(timeline))
    assert (
        sum(
            isinstance(item, otio.schema.Transition)
            for track in again.video_tracks()
            for item in track
        )
        == 4
    )
