"""UR69: where a published video's viewers leave, read off Studio's curve."""

import json

import pytest

from urdido import retention
from urdido.retention import RetentionRefused

SRT = """1
00:00:00,400 --> 00:00:05,000
Em setembro, a Anthropic juntava trinta mil mudanças por dia.

2
00:00:05,000 --> 00:00:20,000
Hoje eu quero te contar, com calma.

3
00:00:50,000 --> 00:00:58,000
O Scion guarda cada mudança.
"""


def write(tmp_path, name, text):
    file = tmp_path / name
    file.write_text(text, encoding="utf-8")
    return file


def test_a_studio_export_is_read_in_portuguese_and_by_audience(tmp_path):
    plain = write(
        tmp_path,
        "Todos.csv",
        "Posição no vídeo (%),Retenção absoluta de público (%)\n"
        "0,100\n1,82.35\n2,59.31\n",
    )
    assert retention.curve(plain) == [(0.0, 100.0), (1.0, 82.35), (2.0, 59.31)]
    split = write(
        tmp_path,
        "Tráfego.csv",
        "Posição no vídeo (%),Tipo de público,Retenção absoluta de público (%)\n"
        "0,Orgânicos,82.61\n0,Pago,102.48\n1,Orgânicos,39.13\n1,Pago,96.04\n",
    )
    assert retention.curve(split, "Orgânicos") == [(0.0, 82.61), (1.0, 39.13)]
    with pytest.raises(
        RetentionRefused, match="--audience with one of Orgânicos, Pago"
    ):
        retention.curve(split)
    with pytest.raises(RetentionRefused, match="no curve"):
        retention.curve(
            write(
                tmp_path, "Atividade.csv", "Posição no vídeo (%),Começaram a assistir\n"
            )
        )


def test_the_report_names_the_hook_the_cliffs_and_what_was_said(tmp_path):
    cues = retention.captions(write(tmp_path, "cut.srt", SRT))
    assert (
        cues[1].text == "Hoje eu quero te contar, com calma." and cues[0].start == 0.4
    )
    # 100 s, one sample a percent: a steep opening, then a cliff at 54 s, then flat.
    points = [(p, max(10.0, 100 - p * 3)) if p < 30 else (p, 10.0) for p in range(101)]
    points = [(p, r - (5 if p >= 54 else 0)) for p, r in points]
    report = retention.read(
        points, 100.0, cues, [{"src": "post", "start": 50.0, "dur": 10.0}]
    )
    assert report["hook"] == {"window": 30.0, "points": 90.0, "grade": "severe"}
    assert report["first_5s"] == 15.0
    big = max(report["cliffs"], key=lambda c: c["points"])
    assert (
        big["at"] == 53.5 and big["shot"] == "post" and "O Scion guarda" in big["said"]
    )
    assert len(report["cliffs"]) == 5
    assert "opening loses them" in report["verdict"]
    assert "hook: 90.0 points lost in the first 30 s, severe" in retention.text(report)


def curve_csv(tmp_path, name, loss):
    rows = "".join(f"{p},{100 - p * loss}\n" for p in range(101))
    return write(
        tmp_path, name, "Position (%),Absolute audience retention (%)\n" + rows
    )


def test_a_variant_is_named_kept_and_compared_with_the_cut_it_replaced_ur5(tmp_path):
    srt = write(tmp_path, "cut.srt", SRT)
    base = write(
        tmp_path,
        "base.toml",
        '[video]\nname = "wordpress"\nlanguages = { en = "eng" }\n'
        'published = "https://youtu.be/one"\n',
    )
    second = write(
        tmp_path,
        "second.toml",
        '[video]\nname = "wordpress2"\nlanguages = { en = "eng" }\n'
        'base = "../wordpress"\npublished = "https://youtu.be/two"\n',
    )
    first = tmp_path / "reports" / "wordpress.json"
    common = ["--captions", str(srt), "--seconds", "100"]
    curve = str(curve_csv(tmp_path, "a.csv", 0.6))
    assert (
        retention.main([curve, *common, "--video", str(base), "--out", str(first)]) == 0
    )
    kept = json.loads(first.read_text("utf-8"))
    assert kept["variant"]["published"] == "https://youtu.be/one"
    assert kept["curve"]["file"] == "a.csv"
    assert len(kept["curve"]["sha256"]) == 64
    again = tmp_path / "reports" / "wordpress2.json"
    curve = str(curve_csv(tmp_path, "b.csv", 0.3))
    compared = ["--against", str(first), "--out", str(again)]
    assert retention.main([curve, *common, "--video", str(second), *compared]) == 0
    report = json.loads(again.read_text("utf-8"))
    assert report["variant"]["base"] == "../wordpress"
    assert report["against"]["variant"]["name"] == "wordpress"
    assert report["against"]["changes"]["end"] == pytest.approx(30.0)
    assert report["against"]["changes"]["hook"] < 0
    shown = retention.text(report)
    assert shown.startswith("variant wordpress2 of ../wordpress, published at")
    assert "against wordpress: hook -9" in shown


def test_a_short_is_never_compared_with_a_long_cut(tmp_path):
    long = retention.read([(p, 100 - p * 0.5) for p in range(101)], 100.0, [])
    short = retention.read([(p, 100 - p * 0.5) for p in range(101)], 40.0, [])
    with pytest.raises(RetentionRefused, match="not compared"):
        retention.against(short, long, tmp_path / "long.json")


def test_a_short_reads_its_first_three_seconds_and_a_flat_curve_blames_the_title():
    flat = [(p, 100 - p * 0.05) for p in range(101)]
    report = retention.read(flat, 40.0, [])
    assert (
        report["short"]
        and report["hook"]["window"] == 3.0
        and report["hook"]["grade"] == "healthy"
    )
    assert report["cliffs"] == [] and "title and thumbnail" in report["verdict"]
