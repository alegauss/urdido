"""UR129: an explainer is mixed by the shared mixer, at its declared loudness."""

import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from urdido.pipelines import explainer

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "first-video"


def test_the_explainer_has_no_mixer_of_its_own():
    assert not hasattr(explainer, "mixed")


def _integrated(file: Path) -> float:
    out = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(file), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        text=True,
    ).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", out)[-1])


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not on PATH",
)
def test_an_explainer_is_mastered_at_its_declared_target(tmp_path):
    from urdido.build import main

    folder = tmp_path / "first-video"
    shutil.copytree(
        EXAMPLE, folder, ignore=shutil.ignore_patterns("video", "narration", "footage")
    )
    toml = folder / "video.toml"
    toml.write_text(
        toml.read_text("utf-8").replace("[audio]\n", "[audio]\ntarget = -20.0\n"),
        "utf-8",
    )
    spec = importlib.util.spec_from_file_location("media", folder / "make_media.py")
    media = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(media)
    media.main(folder)
    assert main([str(toml), "--language", "en"]) == 0
    built = folder / "video" / "first-video.en.mp4"
    assert abs(_integrated(built) - (-20.0)) < 1.0
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name",
         "-of", "json", str(built)],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    assert "aac" in {s["codec_name"] for s in json.loads(probe.stdout)["streams"]}
