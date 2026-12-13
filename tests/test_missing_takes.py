"""UR130: a narrated cut is refused with a line's take missing, in every kind."""

import importlib.util
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from urdido.errors import Refused
from urdido.narration import TAKE_MISSING, Takes, missing_takes
from urdido.pipelines.finishing import Finishing

ROOT = Path(__file__).resolve().parents[1]
STARTER = ROOT / "examples" / "chaptered-video"
SCRIPT = {
    "voice": "v",
    "model": "m",
    "intro": {"en": "Hello."},
    "chapters": {
        "1": {"card": {"en": "One."}, "result": {"en": ""}},
        "2": {"card": {"en": "Two."}, "result": {"en": "Done."}},
    },
    "outro": {"en": "Bye."},
}


def test_a_line_with_words_and_no_take_is_missing(tmp_path):
    takes = Takes(SCRIPT, str(tmp_path))
    assert missing_takes(takes, "en") == [
        "intro",
        "chapter-1",
        "chapter-2",
        "chapter-2-result",
        "outro",
    ]  # chapter-1-result says nothing, so it needs no take


def build(plan=False, cards=False):
    return SimpleNamespace(language="en", args=SimpleNamespace(plan=plan, cards=cards))


def test_a_render_is_refused_and_a_plan_or_the_cards_are_not(tmp_path):
    takes = Takes(SCRIPT, str(tmp_path))
    with pytest.raises(Refused) as refused:
        Finishing.refuse_missing_takes(build(), takes)
    assert str(refused.value).startswith("urdido build: intro, chapter-1,")
    assert str(refused.value).endswith(f"no current en take; {TAKE_MISSING}")
    Finishing.refuse_missing_takes(build(plan=True), takes)
    Finishing.refuse_missing_takes(build(cards=True), takes)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not on PATH")
def test_a_narrated_chaptered_video_with_no_takes_plans_and_is_not_rendered(tmp_path):
    pytest.importorskip("fontTools")
    pytest.importorskip("playwright.sync_api")
    from urdido.build import main

    folder = tmp_path / "narrated"
    shutil.copytree(
        STARTER, folder, ignore=shutil.ignore_patterns("video", "recording", "fonts")
    )
    toml = folder / "video.toml"
    toml.write_text(
        toml.read_text("utf-8").replace("silent = true\n", "")
        + '\n[narration]\nscript = "script.json"\ntakes = "narration"\n',
        "utf-8",
    )
    (folder / "script.json").write_text(json.dumps(SCRIPT), "utf-8")
    spec = importlib.util.spec_from_file_location("media", folder / "make_media.py")
    media = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(media)
    media.main(folder)
    assert main([str(toml), "--language", "en", "--plan"]) == 0
    with pytest.raises(Refused, match="no current en take"):
        from urdido.build import make

        make(toml, "en")
