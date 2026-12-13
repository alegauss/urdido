"""UR53: a page film made from the quotes a video declares, through the web capture."""

import tomllib
from pathlib import Path

import pytest

from urdido import page, providers
from urdido.declaration import check
from urdido.errors import DeclarationError, Refused

DECLARATION = """
[video]
name = "scion"
languages = { en = "eng" }

[source]
kind = "explainer"
shots = "shots.json"

[narration]
script = "script.json"
takes = "narration"

[page.scenes.post]
url = "https://example.org/post"
find = ["The first sentence.", "A \\"quoted\\" second."]
hold = 3.0
within = "p"

[page.scenes.other]
url = "https://example.org/other"
find = ["Elsewhere."]
"""


def declared(tmp_path) -> Path:
    toml = tmp_path / "video.toml"
    toml.write_text(DECLARATION, encoding="utf-8")
    return toml


def test_a_page_scene_is_declared_and_checked(tmp_path):
    document = tomllib.loads(DECLARATION)
    assert check(document) == []
    document["page"]["scenes"]["post"]["find"] = "one sentence"
    assert any("[page.scenes.post.find]" in p or "find" in p for p in check(document))


def test_the_visit_finds_highlights_and_holds_each_sentence():
    scene = tomllib.loads(DECLARATION)["page"]["scenes"]["post"]
    planned = tomllib.loads(page.visit(scene, "footage/page/post.webm", [1920, 1080]))
    assert planned["web"] == {
        "url": "https://example.org/post",
        "viewport": [1920, 1080],
        "out": "footage/page/post.webm",
    }
    does = [
        next(k for k in step if k in ("hold", "find", "highlight"))
        for step in planned["step"]
    ]
    assert does == ["hold", "find", "highlight", "hold", "find", "highlight", "hold"]
    assert planned["step"][1] == {"find": "The first sentence.", "within": "p"}
    assert planned["step"][4]["find"] == 'A "quoted" second.'
    assert planned["step"][5]["highlight"] == 'A "quoted" second.'
    assert planned["step"][2]["name"] == "quote-1"
    assert planned["step"][2]["within"] == "p"
    assert planned["step"][3]["hold"] == 3.0


def test_each_scene_is_filmed_into_the_footage_the_explainer_reads(
    tmp_path, monkeypatch
):
    toml = declared(tmp_path)
    visits = []

    def filmed(root, source):
        visit = tomllib.loads((Path(root) / source).read_text("utf-8"))
        visits.append(source)
        out = Path(root) / visit["web"]["out"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"webm")
        return {}

    monkeypatch.setattr(providers, "capture_web", filmed)
    films = page.capture(toml)
    assert [f.relative_to(tmp_path).as_posix() for f in films] == [
        "footage/page/post.webm",
        "footage/page/other.webm",
    ]
    assert all(v.endswith(".web.toml") for v in visits)
    assert page.capture(toml, "other") == [tmp_path / "footage/page/other.webm"]


def test_a_capture_that_writes_no_film_is_refused(tmp_path, monkeypatch):
    toml = declared(tmp_path)
    monkeypatch.setattr(providers, "capture_web", lambda root, source: {})
    with pytest.raises(Refused, match="wrote no footage/page/post.webm"):
        page.capture(toml, "post")


def test_an_unknown_scene_or_an_empty_quote_list_is_refused(tmp_path):
    toml = declared(tmp_path)
    with pytest.raises(DeclarationError, match="no scene nowhere"):
        page.capture(toml, "nowhere")
    with pytest.raises(DeclarationError, match="find is a list"):
        page.scenes_of({"scenes": {"post": {"url": "https://x.test", "find": []}}})
