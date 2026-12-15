"""Suite-wide switches.

A test marked `full` encodes minutes of video. It runs only where `URDIDO_FULL=1`
(the nightly CI job, or a desk that asks for it), and skips by name everywhere else.

Cards draw with Playwright's own Chromium (UR29), which CI installs. A desk without it
but with Microsoft Edge draws with Edge instead, unless E2E_CHANNEL already says.
"""

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

FULL = os.environ.get("URDIDO_FULL") == "1"


def _browser_for_this_desk() -> None:
    if os.environ.get("E2E_CHANNEL"):
        return
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return
    with sync_playwright() as p:
        if Path(p.chromium.executable_path).is_file():
            return
    edge = "Microsoft/Edge/Application/msedge.exe"
    roots = ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")
    if any((Path(os.environ.get(root, "")) / edge).is_file() for root in roots):
        os.environ["E2E_CHANNEL"] = "msedge"


_browser_for_this_desk()


@pytest.fixture(autouse=True)
def _no_running_build():
    """A build sets the declaration and language its refusals name (UR66, UR133); each
    test starts with neither, so one test's build never speaks in another's."""
    from urdido.narration_words import DECLARATION, LANGUAGE

    tokens = DECLARATION.set(None), LANGUAGE.set(None)
    yield
    DECLARATION.reset(tokens[0])
    LANGUAGE.reset(tokens[1])


def pytest_collection_modifyitems(config, items):
    if FULL:
        return
    skip = pytest.mark.skip(reason="full encode: set URDIDO_FULL=1 to run it")
    for item in items:
        if "full" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def cut(tmp_path, monkeypatch):
    """An illustrated cut whose every input is declared and valid, with no render
    allowed: a render subprocess or encoder detection fails the test (VM56)."""
    from fonts import synthetic_font
    from urdido import cache, media

    monkeypatch.setattr(media, "seconds", lambda file: 3.0)
    monkeypatch.setattr(
        media,
        "detect_encoder",
        lambda: pytest.fail("encoder detection ran before validation"),
    )
    monkeypatch.setattr(
        media, "ffmpeg", lambda args: pytest.fail("render subprocess started")
    )

    def write(name, data):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    script = {
        "voice": "test",
        "model": "test",
        "intro": {"en": "Hello"},
        "outro": {"en": "Goodbye"},
        "chapters": {},
    }
    write("script.json", script)
    for name in ("intro", "outro"):
        path = tmp_path / f"narration/en/{name}.mp3"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
        write(
            f"narration/en/{name}.mp3.prov.json",
            {
                "prompt": script[name]["en"],
                "details": {"voice": "test"},
                "engine": {"model": "test"},
            },
        )
        write(
            f"narration/en/{name}.words.json",
            {
                "sha256": cache.file_hash(path),
                "words": [{"text": script[name]["en"], "start": 0.1, "end": 1.0}],
            },
        )
    pytest.importorskip("fontTools")
    synthetic_font(tmp_path / "font.ttf")
    (tmp_path / "logo.svg").write_text("logo fixture")
    cards = {
        "theme": {
            "fonts": {
                "dir": str(tmp_path),
                "display": {"files": {"800": "font.ttf"}},
                "text": {"file": "font.ttf"},
            },
            "colors": {"text": "#fff", "muted": "#ccc", "accent": "#0f0"},
            "background": "#000",
        }
    }
    write("cards.json", cards)
    story = {
        "logo": "logo.svg",
        "brand": "Fixture",
        "series": "Test",
        "sources": {"own": {"label": "Fixture", "url": "https://example.org"}},
        "scenes": {
            name: [{"id": name, "title": name, "kicker": "", "source": "own"}]
            for name in ("intro", "outro")
        },
    }
    story["scenes"]["intro"][0]["caption"] = ""
    write("story.json", story)
    write(
        "highlights.json",
        {
            "style": {"font": "Fixture", "color": "#00ff00"},
            "lines": {"intro": [{"show": "Hello"}]},
        },
    )
    write("translations.json", {"intro": ["Olá"], "outro": ["Tchau"]})
    declaration = tmp_path / "video.toml"
    declaration.write_text(
        """[video]
name="test"
languages={en="eng"}
folders={en="en"}
[source]
kind="illustrated"
declaration="story.json"
[narration]
script="script.json"
takes="narration"
[cards]
declaration="cards.json"
[highlights]
declaration="highlights.json"
fonts="."
[captions.translations.pt]
file="translations.json"
""",
        encoding="utf-8",
    )
    return SimpleNamespace(
        folder=tmp_path,
        declaration=declaration,
        write=write,
        story=story,
        script=script,
        cards=cards,
    )
