"""UR128: a recording's chapters.json is checked, and the chaptered starter builds."""

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from urdido.declaration import check_side_files

ROOT = Path(__file__).resolve().parents[1]
STARTER = ROOT / "examples" / "chaptered-video"

RECORDED = {
    "record": True,
    "language": "en",
    "chapters": [
        {
            "title": "1. Install",
            "start": 0.5,
            "end": 9.0,
            "voice": {"name": "chapter-1", "at": 1.0},
            "result": None,
            "highlight": 4.2,
            "focus": [{"at": 3.0, "box": {"x": 1, "y": 2, "width": 3, "height": 4}}],
            "skip": [{"from": 5.0, "to": 6.0}],
        }
    ],
}


def checked(tmp_path, chapters, folder="rec"):
    (tmp_path / "rec").mkdir(exist_ok=True)
    (tmp_path / "rec" / "chapters.json").write_text(json.dumps(chapters), "utf-8")
    decl = {"source": {"kind": "chaptered", "folder": folder}}
    return check_side_files(decl, lambda f: tmp_path / f)


def test_a_recording_as_the_product_writes_it_passes(tmp_path):
    assert checked(tmp_path, RECORDED) == []
    assert checked(tmp_path, RECORDED, {"en": "rec", "pt-BR": "elsewhere"}) == []


def test_a_misspelled_or_mistyped_mark_is_refused(tmp_path):
    chapter = {**RECORDED["chapters"][0], "skips": [], "start": "0.5"}
    found = checked(tmp_path, {**RECORDED, "chapters": [chapter]})
    assert any("skips" in p and "skip" in p for p in found)
    assert any("[chapters.start]" in p and "number" in p for p in found)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not on PATH")
def test_the_starter_passes_check_and_plans(tmp_path):
    pytest.importorskip("fontTools")
    pytest.importorskip("playwright.sync_api")
    from urdido.build import main
    from urdido.declaration import main as check

    folder = tmp_path / "chaptered-video"
    shutil.copytree(
        STARTER, folder, ignore=shutil.ignore_patterns("video", "recording", "fonts")
    )
    spec = importlib.util.spec_from_file_location("media", folder / "make_media.py")
    media = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(media)
    assert media.main(folder) == 0
    assert check([str(folder / "video.toml")]) == 0
    assert main([str(folder / "video.toml"), "--language", "en", "--plan"]) == 0
    plan = folder / "video" / "parts" / "chaptered-video.en.plan.json"
    assert json.loads(plan.read_text("utf-8"))["total"] > 10
