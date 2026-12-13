"""UR3: the end screen and the cards are declared, checked against the cut, planned."""

import json
import shutil

import pytest

from urdido import endscreen
from urdido.declaration import check
from urdido.pipelines import explainer


def declaration(**endscreen_keys):
    return {
        "video": {"name": "demo", "languages": {"en": "eng"}, "folders": {"en": "en"}},
        "narration": {"script": "script.json", "takes": "narration"},
        "cards": {"declaration": "cards.json", "words": "w"},
        "source": {
            "kind": "explainer",
            "shots": "shots.json",
            "end": 24.0,
            "closing": {"en": {"title": "See you"}},
        },
        "endscreen": {"next": "https://youtu.be/next", **endscreen_keys},
    }


def test_a_declared_end_screen_with_room_for_it_passes():
    assert (
        check(
            declaration(
                title={"en": "Scion"}, cards=[{"at": 30, "url": "https://youtu.be/a"}]
            )
        )
        == []
    )


def test_the_closing_hold_must_cover_the_end_screen_and_the_closing_words():
    document = declaration()
    document["source"]["end"] = 4.5
    (problem,) = check(document)
    assert "covers the last 20 s" in problem and "holds 4.5 s" in problem
    assert "closing words need 2 s" in problem and "raise [source] end to 22" in problem


def test_without_closing_words_the_hold_needs_only_the_end_screen():
    document = declaration(seconds=10)
    document["source"].update(end=10.0, closing={})
    assert check(document) == []


def test_an_end_screen_outside_youtube_bounds_is_refused():
    assert any("covers 5 to 20 s" in p for p in check(declaration(seconds=3)))
    assert any("covers 5 to 20 s" in p for p in check(declaration(seconds=25)))


def test_more_than_two_cards_are_refused():
    cards = [{"at": n, "url": "https://youtu.be/a"} for n in (10, 20, 30)]
    assert any("3 cards; at most 2" in p for p in check(declaration(cards=cards)))


def test_a_scenes_or_chaptered_video_takes_an_end_screen_without_a_closing_hold():
    document = declaration()
    document["source"] = {"kind": "scenes", "listing": "listing.json"}
    assert check(document) == []
    document["source"] = {
        "kind": "chaptered",
        "folder": "story",
        "recording": "story.webm",
        "chapters": 3,
    }
    assert check(document) == []


class _Takes:
    def takes(self, name, languages, current_language=None):
        return []


def test_a_scenes_video_gains_a_wordless_tail_after_its_last_scene(monkeypatch):
    from urdido.assemble import scenes as assemble
    from urdido.cards.html import Frame
    from urdido.sources.scenes import Scene
    from urdido.timeline import plan

    monkeypatch.setattr(assemble.cardhtml, "style", lambda theme, frame: "")
    video = assemble.ScenesVideo(
        name="promo",
        language="en",
        frame=Frame(1920, 1080),
        scenes=[Scene("intro", "intro.webm", 3.0)],
        takes=_Takes(),
        script={"chapters": {}},
        theme=None,
        words={},
        parts="parts",
        endscreen=20.0,
    )
    pieces = plan(video.compose())["pieces"]
    assert pieces[-1]["source"].endswith("endscreen.png")
    assert pieces[-1]["length"] == pytest.approx(20.0)
    assert pieces[-1]["at"] == pytest.approx(0) and pieces[-1]["still"]


def test_the_contact_sheet_looks_at_the_closing_card_before_the_end_screen():
    from urdido.review import scene_moments

    placed = [{"file": "t/outro.mp3", "at": 1.0, "length": 2.0, "text": "Bye."}]
    moments = scene_moments(placed, {"chapters": {}}, "en", 30.0, free=20.0)
    assert [(m["label"], m["at"]) for m in moments][-2:] == [
        ("closing card", 9.5),
        ("end screen", 29.5),
    ]


def test_an_end_screen_needs_the_video_it_points_at():
    document = declaration()
    del document["endscreen"]["next"]
    assert any("next" in p for p in check(document))


def test_the_plan_places_the_end_screen_and_the_cards_in_the_cut():
    shown = {
        "next": "https://youtu.be/n",
        "title": {"en": "Scion"},
        "cards": [
            {"at": 95, "url": "https://youtu.be/b", "title": "B"},
            {"at": 40, "url": "https://youtu.be/a"},
        ],
    }
    planned = endscreen.plan(shown, "en", 230.4, 20.0, True)
    assert planned["from"] == pytest.approx(210.4) and planned["from_stamp"] == "3:30"
    assert planned["next"] == {"url": "https://youtu.be/n", "title": "Scion"}
    assert [c["stamp"] for c in planned["cards"]] == ["0:40", "1:35"]


def test_a_card_under_the_end_screen_or_a_cut_shorter_than_it_is_refused():
    shown = {
        "next": "https://youtu.be/n",
        "cards": [{"at": 215, "url": "https://youtu.be/a"}],
    }
    with pytest.raises(
        ValueError, match="falls in the end screen, which starts at 210.0 s"
    ):
        endscreen.plan(shown, "en", 230.0, 20.0, True)
    with pytest.raises(ValueError, match="shorter than its 20 s end screen"):
        endscreen.plan({"next": "x"}, "en", 12.0, 20.0, True)


REPORT = {
    "length": 230.0,
    "cliffs": [
        {"at": 40.0, "points": 1.2},
        {"at": 95.0, "points": 4.5},
        {"at": 150.0, "points": 2.0},
    ],
}


def test_a_card_stands_before_the_drop_it_names():
    shown = {
        "next": "https://youtu.be/n",
        "cards": [
            {"at": "drop:1", "url": "https://youtu.be/a"},
            {"at": "drop:2", "url": "https://youtu.be/b"},
        ],
    }
    planned = endscreen.plan(shown, "en", 230.0, 20.0, True, REPORT)
    assert [(c["at"], c["drop"]) for c in planned["cards"]] == [
        (92.0, "drop:1"),
        (147.0, "drop:2"),
    ]


def test_a_drop_card_without_its_report_or_of_another_cut_is_refused():
    shown = {"next": "x", "cards": [{"at": "drop:1", "url": "u"}]}
    with pytest.raises(ValueError, match="reads \\[endscreen\\] retention"):
        endscreen.plan(shown, "en", 230.0, 20.0, True)
    with pytest.raises(ValueError, match="report is of a 230.0 s cut"):
        endscreen.plan(shown, "en", 200.0, 20.0, True, REPORT)
    with pytest.raises(ValueError, match="has 3 drops, no drop:4"):
        endscreen.plan(
            {**shown, "cards": [{"at": "drop:4", "url": "u"}]},
            "en",
            230.0,
            20.0,
            True,
            REPORT,
        )


def test_the_report_is_read_from_the_declaration(tmp_path):
    report = tmp_path / "promo.en.json"
    report.write_text(json.dumps(REPORT), encoding="utf-8")
    decl = {
        "endscreen": {
            "next": "x",
            "retention": {"en": "promo.en.json"},
            "cards": [{"at": "drop:1", "url": "u"}],
        }
    }
    planned = endscreen.planned(decl, "en", 230.0, lambda p: tmp_path / p)
    assert planned["cards"][0]["at"] == 92.0
    with pytest.raises(Exception, match="no retention report at"):
        endscreen.planned(
            {"endscreen": {**decl["endscreen"], "retention": "x.json"}},
            "en",
            230.0,
            lambda p: tmp_path / p,
        )


def test_a_title_table_without_the_language_is_refused():
    with pytest.raises(ValueError, match="title has no pt-BR entry"):
        endscreen.plan(
            {"next": "x", "title": {"en": "Scion"}}, "pt-BR", 100.0, 20.0, True
        )


def test_the_closing_words_stop_where_the_end_screen_starts():
    made = {"title": "One", "length": 30.0, "callouts": []}
    ass = explainer.titles(
        made, explainer.DEFAULT_STYLES, {"title": "Bye"}, end=24.0, free=20.0
    )
    assert "0:00:06.20,0:00:10.00,Title" in ass


def test_the_plan_is_written_beside_the_description(tmp_path):
    planned = endscreen.plan({"next": "https://youtu.be/n"}, "en", 60.0, 20.0, False)
    file = endscreen.write(tmp_path, "demo.en", planned)
    assert file.name == "demo.en.endscreen.json"
    assert json.loads(file.read_text("utf-8"))["subscribe"] is False


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not here",
)
def test_an_explainer_plan_carries_its_end_screen(tmp_path):
    from test_explainer_render import project
    from urdido.build import main

    toml = project(tmp_path)
    text = toml.read_text("utf-8").replace("end = 1.5", "end = 7.5")
    toml.write_text(
        text + '[endscreen]\nnext = "https://youtu.be/n"\nseconds = 5\n',
        encoding="utf-8",
    )
    assert main([str(toml), "--language", "pt-BR", "--plan"]) == 0
    plans = list((tmp_path / "video").rglob("*.json"))
    made = next(
        json.loads(p.read_text("utf-8"))
        for p in plans
        if "endscreen" in p.read_text("utf-8")
    )
    assert made["endscreen"]["seconds"] == 5
    assert made["endscreen"]["from"] == pytest.approx(made["length"] - 5)
