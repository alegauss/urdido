"""UR76: Shorts cut from a video urdido did not build, with its transcript."""

import json
import shutil
import subprocess

import pytest

from urdido import providers, shorts

pytestmark = pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
    reason="ffmpeg is not here",
)

LOOK = (
    '[shorts.look]\nnight = "#0b1410"\naccent = "#2BCB6B"\nink = "#111111"\n'
    'title_font = "Arial"\ntext_font = "Arial"\n'
)


def program(folder, size="1280x720", seconds=60):
    video = folder / "programa.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={size}:rate=30:duration={seconds}",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=330:duration={seconds}",
            "-shortest",
            "-pix_fmt",
            "yuv420p",
            str(video),
        ],
        check=True,
    )
    # Letters, not digits: the cutter paints every number in the accent colour.
    words = [
        {
            "text": f"w{chr(97 + i // 26)}{chr(97 + i % 26)}",
            "start": i * 0.8,
            "end": i * 0.8 + 0.6,
        }
        for i in range(70)
    ]
    (folder / "programa.words.json").write_text(json.dumps({"words": words}), "utf-8")
    return video


def declared(folder, start=5.0, length=24.0, transcript="programa.words.json"):
    toml = folder / "video.toml"
    toml.write_text(
        '[shorts]\nvideo = "programa.mp4"\n'
        f'transcript = "{transcript}"\n'
        'out = "shorts/programa-{n}-{language}"\n'
        'tags = ["#jogos", "#ofertas", "#games"]\n' + LOOK + "[[shorts.cut]]\nn = 1\n"
        f"start = {start}\nlength = {length}\n"
        'hook = ["Um jogo de corrida", "por R$ 9,90"]\n'
        'title = "R$ 9,90 por um jogo de corrida #shorts"\n'
        'text = "O preço caiu esta semana."\n',
        encoding="utf-8",
    )
    return toml


@pytest.fixture(autouse=True)
def no_provider(monkeypatch):
    monkeypatch.setattr(providers, "available", lambda: False)
    monkeypatch.setattr(providers, "unavailable", lambda: "no provider in the test")


def test_a_stretch_of_an_outside_video_becomes_a_vertical_short(tmp_path):
    program(tmp_path)
    toml = declared(tmp_path)
    assert shorts.main([str(toml), "--language", "pt-BR"]) == 0
    made = tmp_path / "shorts" / "programa-1-pt-BR.mp4"
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height",
            "-of",
            "json",
            str(made),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    streams = json.loads(probe.stdout)["streams"]
    picture = next(s for s in streams if s["codec_type"] == "video")
    assert (picture["width"], picture["height"]) == (1080, 1920)
    assert any(s["codec_type"] == "audio" for s in streams)
    ass = (tmp_path / "shorts" / "work" / "programa-1-pt-BR.ass").read_text("utf-8")
    # Word 7 starts at 5.6 s, inside the stretch from 5 s; word 6 at 4.8 s is outside.
    assert "wah" in ass
    assert "wag" not in ass
    assert (tmp_path / "shorts" / "programa-1-pt-BR.txt").is_file()


def test_the_check_reads_the_stretch_without_encoding(tmp_path, capsys):
    program(tmp_path)
    toml = declared(tmp_path, length=70.0)
    assert shorts.main([str(toml), "--language", "pt-BR", "--check"]) == 1
    assert "past the video's 60.0 s" in capsys.readouterr().err


def test_a_stretch_over_a_minute_is_refused(tmp_path, capsys):
    program(tmp_path, seconds=90)
    toml = declared(tmp_path, start=0.0, length=80.0)
    assert shorts.main([str(toml), "--language", "pt-BR", "--check"]) == 1
    assert "length.hard" in capsys.readouterr().err


def test_a_missing_transcript_or_a_vertical_source_is_refused(tmp_path, capsys):
    program(tmp_path)
    toml = declared(tmp_path, transcript="missing.words.json")
    assert shorts.main([str(toml), "--language", "pt-BR"]) == 1
    assert "no transcript at" in capsys.readouterr().err
    program(tmp_path, size="720x1280")
    toml = declared(tmp_path)
    assert shorts.main([str(toml), "--language", "pt-BR"]) == 1
    assert "already vertical" in capsys.readouterr().err
