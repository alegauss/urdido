"""UR81: a series of one structure expanded from a template and a data file."""

import json

import pytest

from urdido import expand
from urdido.declaration import SCRIPT, STORYBOARD, walk
from urdido.errors import DeclarationError

TEMPLATE = {
    "script": {
        "voice": "v",
        "model": "m",
        "intro": {"pt-BR": "Os jogos da semana."},
        "outro": {"pt-BR": "Até amanhã."},
    },
    "chapter": {
        "title": {"pt-BR": "{title}"},
        "card": {"pt-BR": "{hook}"},
        "result": {"pt-BR": "{line}"},
    },
    "storyboard": {"sources": {"store": {"label": "Steam", "url": "https://store"}}},
    "scene": [
        {"id": "game-{n}", "title": "{title}", "kicker": "{studio}", "source": "store"}
    ],
    "result_scene": [{"id": "game-{n}-r", "title": "{price}", "source": "store"}],
}
ITEMS = [
    {
        "title": "Hades",
        "studio": "Supergiant",
        "hook": "Um roguelike.",
        "line": "Fim.",
        "price": "R$ 47",
    },
    {
        "title": "Celeste",
        "studio": "EXOK",
        "hook": "Uma montanha.",
        "line": "Subiu.",
        "price": "R$ 36",
    },
]


def test_each_item_becomes_a_chapter_and_its_scenes():
    script, storyboard = expand.expand(TEMPLATE, ITEMS)
    assert script["chapters"]["2"] == {
        "title": {"pt-BR": "Celeste"},
        "card": {"pt-BR": "Uma montanha."},
        "result": {"pt-BR": "Subiu."},
    }
    assert storyboard["scenes"]["chapter-1"][0] == {
        "id": "game-1",
        "title": "Hades",
        "kicker": "Supergiant",
        "source": "store",
    }
    assert storyboard["scenes"]["chapter-2-result"][0]["title"] == "R$ 36"
    assert script["intro"] == TEMPLATE["script"]["intro"]  # the template is not changed
    assert "chapters" not in TEMPLATE["script"]


def test_the_expanded_files_are_held_to_the_ordinary_schema():
    script, storyboard = expand.expand(TEMPLATE, ITEMS)
    found = []
    walk(script, SCRIPT, "script.json", "", found)
    walk(storyboard, STORYBOARD, "storyboard.json", "", found)
    assert found == []


def test_an_item_lacking_a_field_is_refused_by_number_and_field():
    items = [ITEMS[0], {k: v for k, v in ITEMS[1].items() if k != "studio"}]
    with pytest.raises(DeclarationError, match=r"item 2 \(Celeste\) has no studio"):
        expand.expand(TEMPLATE, items)


def test_a_field_alone_keeps_its_value_whole():
    assert expand.filled("{tags}", {"tags": ["a", "b"]}, 1) == ["a", "b"]
    assert expand.filled("#{n} {title}", {"title": "X"}, 3) == "#3 X"


def test_a_folder_of_programs_builds_only_the_ones_that_changed(tmp_path):
    template = tmp_path / "template.json"
    video = '[video]\nname = "{name}"\nlanguages = { "pt-BR" = "por" }\n'
    template.write_text(json.dumps({**TEMPLATE, "video": video}), encoding="utf-8")
    folder = tmp_path / "programas"
    folder.mkdir()
    for name in ("p1", "p2"):
        (folder / f"{name}.json").write_text(json.dumps(ITEMS), encoding="utf-8")
    built = []

    def build(declaration, language):
        built.append((declaration.parent.name, language))

    out = tmp_path / "out"
    first = expand.series(template, folder, out, "pt-BR", build)
    assert first == {"p1": "built", "p2": "built"}
    assert 'name = "p2"' in (out / "p2" / "video.toml").read_text("utf-8")
    assert expand.series(template, folder, out, "pt-BR", build) == {
        "p1": "current",
        "p2": "current",
    }
    (folder / "p2.json").write_text(json.dumps(ITEMS[:1]), encoding="utf-8")
    assert expand.series(template, folder, out, "pt-BR", build)["p2"] == "built"
    assert built == [("p1", "pt-BR"), ("p2", "pt-BR"), ("p2", "pt-BR")]


def test_the_command_writes_the_script_and_the_storyboard(tmp_path):
    template = tmp_path / "template.json"
    template.write_text(json.dumps(TEMPLATE), encoding="utf-8")
    items = tmp_path / "programa-12.json"
    items.write_text(json.dumps({"items": ITEMS}), encoding="utf-8")
    out = tmp_path / "programa-12"
    assert expand.main([str(template), str(items), "--out", str(out)]) == 0
    written = json.loads((out / "storyboard.json").read_text("utf-8"))
    assert sorted(written["scenes"]) == [
        "chapter-1",
        "chapter-1-result",
        "chapter-2",
        "chapter-2-result",
    ]
    with pytest.raises(DeclarationError, match="lists no items"):
        expand.items_of({"items": []})
