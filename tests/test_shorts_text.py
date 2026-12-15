"""UR108: on-screen text a Short's crop would cut in half is named before encoding."""

import pytest

from urdido import shorts

RULES = shorts.Rules()
CUT = shorts.Cut(n=1, takes=("intro",), hook=("a", "b"), title="t", text="x")
PLAN = {
    "length": 20.0,
    "shots": [{"src": "a", "start": 0.0}, {"src": "b", "start": 2.0}],
    "segments": [],
}
SPAN = shorts.Span(start=0.0, voice_end=6.0, clip=6.0, length=6.0)


def asking(blocks, calls):
    def ask(root, video, seconds, boxes=False):
        calls.append((video, list(seconds), boxes))
        return {"frames": [{"at": at, "blocks": blocks.get(at, [])} for at in seconds]}

    return ask


def test_text_the_crop_runs_through_is_advised(tmp_path):
    picture = tmp_path / "work" / "picture.mp4"
    calls = []
    menu = {"text": "NEW GAME", "box": [0.05, 0.40, 0.30, 0.50]}  # past x 0.125
    whole = {"text": "PLAY", "box": [0.40, 0.40, 0.60, 0.50]}
    found = shorts.cropped_text(
        CUT, PLAN, SPAN, RULES, picture, tmp_path,
        asking({1.0: [menu, whole]}, calls),
    )  # fmt: skip
    # shot a's middle, shot b's (2-6 s), and b's punched half (4-6 s)
    assert calls == [("work/picture.mp4", [1.0, 4.0, 5.0], True)]
    assert len(found) == 1 and found[0]["severity"] == "advise"
    assert "“NEW GAME” (x 0.05-0.30); it keeps x 0.12-0.88" in found[0]["message"]


def test_text_wholly_outside_or_inside_the_window_passes():
    kept = shorts.window(False, RULES)
    assert not shorts.through([0.0, 0.1, 0.1, 0.2], kept)  # cropped away whole
    assert not shorts.through([0.3, 0.1, 0.7, 0.2], kept)  # kept whole
    assert shorts.through([0.8, 0.1, 0.95, 0.2], kept)


def test_a_punched_shot_is_judged_against_its_narrower_window():
    assert shorts.window(True, RULES)[0] > shorts.window(False, RULES)[0]
    long = {**PLAN, "shots": [{"src": "a", "start": 0.0}]}
    at = shorts.moments(long, SPAN, RULES)
    assert (4.5, True) in at  # the punched second half of a 6 s shot


def test_without_the_provider_it_says_it_did_not_check(tmp_path, monkeypatch, capsys):
    from urdido import providers

    monkeypatch.setattr(providers, "available", lambda: False)
    found = shorts.cropped_text(CUT, PLAN, SPAN, RULES, tmp_path / "p.mp4", tmp_path)
    err = capsys.readouterr().err
    assert found == [] and "text under the crop (picture.shows) is unchecked" in err


def test_a_provider_that_cannot_look_leaves_it_unchecked_ur111(tmp_path, capsys):
    from urdido import providers

    def refusing(root, video, seconds, boxes=False):
        raise providers.ProviderRefused(
            "picture.shows refused: [vision] names no model to ask"
        )

    picture = tmp_path / "work" / "picture.mp4"
    found = shorts.cropped_text(CUT, PLAN, SPAN, RULES, picture, tmp_path, refusing)
    err = capsys.readouterr().err
    assert found == []
    assert "short 1: text under the crop (picture.shows) is unchecked" in err
    assert "names no model to ask" in err


@pytest.mark.parametrize("start", [0.0])
def test_an_outside_video_is_sampled_every_three_seconds(start):
    bare = {"length": 20.0, "shots": [], "segments": []}
    assert shorts.moments(bare, SPAN, RULES) == [(1.5, False), (4.5, False)]
