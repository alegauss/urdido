"""Shorts cut by the framework from a built video's plan (UR2)."""

import json
import shutil
import subprocess

import pytest

from urdido import shorts

PLAN = {
    "length": 40.0,
    "segments": [
        {"take": "intro", "start": 0.0, "voice_at": 0.5, "voice": 4.0},
        {"take": "chapter-1", "start": 5.0, "voice_at": 5.4, "voice": 8.0},
        {"take": "chapter-1-result", "start": 14.0, "voice_at": 14.2, "voice": 6.0},
        {"take": "chapter-2", "start": 21.0, "voice_at": 21.3, "voice": 9.0},
    ],
    "shots": [
        {"src": "intro.mp4", "start": 0.0},
        {"src": "origin", "start": 5.0},
        {"src": "terminal:git", "start": 9.0},
        {"src": "talk", "start": 15.0},
        {"src": "card:end", "start": 21.0},
    ],
    "callouts": [
        [6.0, 8.0, "monorepo", "um só repositório"],
        [16.0, 30.0, "30 mil"],
        [25.0, 27.0, "late"],
    ],
}
CUT = shorts.Cut(
    1,
    ("chapter-1", "chapter-1-result"),
    ("A Anthropic faz", "30 mil merges por dia"),
    "30 mil merges por dia: o Git não aguentou #shorts",
    "Texto.",
)
LOOK = shorts.Look("#0b1410", "#2BCB6B", "#111111", "Title Font", "Text Font")
WORDS = [
    {"text": "Em", "start": 0.0, "end": 0.2},
    {"text": "maio", "start": 0.2, "end": 0.6},
    {"text": "eram", "start": 0.6, "end": 0.9},
    {"text": "2500", "start": 0.9, "end": 1.5},
    {"text": "merges.", "start": 1.5, "end": 2.0},
    {"text": "Hoje", "start": 3.0, "end": 3.4},
]


def test_a_short_spans_its_takes_and_ends_its_tail_after_the_last_word():
    rules = shorts.Rules()
    cut = shorts.span(PLAN, CUT, rules)
    assert (cut.start, cut.voice_end) == (5.0, 20.2)
    assert cut.clip == pytest.approx(15.2 + rules.tail)
    assert cut.length == pytest.approx(cut.clip / 1.1)
    with pytest.raises(ValueError, match="takes the plan does not have"):
        shorts.span(PLAN, shorts.Cut(9, ("chapter-9",), ("a", "b"), "t", "x"), rules)


def test_long_shots_are_punched_in_at_their_middle_but_never_a_terminal():
    spans = shorts.punches(PLAN, 5.0, 20.55, shorts.Rules())
    # origin 5-9 and talk 15-20.55 are long; the terminal 9-15 is left whole
    assert spans == [pytest.approx((2.0, 4.0)), pytest.approx((12.775, 15.55))]


def test_captions_follow_the_words_with_the_scripts_spelling_and_hold_until_the_next():
    lines = shorts.word_lines(WORDS, 10.0, 20, {"2500": "2.500"})
    assert [text for *_, text in lines] == ["Em maio eram 2.500", "merges.", "Hoje"]
    assert lines[0][:2] == (10.0, pytest.approx(11.5))
    assert lines[1][1] == pytest.approx(
        12.6
    )  # held 0.6 s past its word, not until 13.0


def test_the_subtitles_loop_back_to_the_hook_with_the_pointer_over_the_last_seconds():
    rules = shorts.Rules()
    cut = shorts.span(PLAN, CUT, rules)
    words = {"chapter-1": WORDS, "chapter-1-result": WORDS[:2]}
    ass = shorts.subtitles(
        PLAN, CUT, cut, words, LOOK, rules, ("A história completa", "tá no canal")
    )
    swap = shorts.stamp(cut.length - rules.pointer)
    assert "Hook,,0,0,0,,{\\an2\\pos(540,330)}A Anthropic faz" in ass
    assert f"{swap},{shorts.stamp(cut.length)},HookKey" in ass and "tá no canal" in ass
    assert "\\c&H6BCB2B&}2500" in ass  # numbers in the accent, as ASS's BGR
    assert "monorepo" in ass and "um só repositório" in ass and "30 mil" in ass
    assert "}late" not in ass  # a callout after the last word stays out
    assert "Style: Hook,Title Font" in ass and "Style: Def,Text Font" in ass


def test_the_graph_speeds_both_streams_normalises_loudness_and_rules_the_picture(
    tmp_path,
):
    rules = shorts.Rules()
    cut = shorts.span(PLAN, CUT, rules)
    built = shorts.graph(cut, [(2.0, 4.0)], LOOK, rules, tmp_path / "a.ass", None)
    assert "between(it,2.00,4.00)" in built and "setpts=(PTS-STARTPTS)/1.1" in built
    assert "atempo=1.1" in built and "loudnorm=I=-14.0:TP=-1.5" in built
    assert built.count("0x2BCB6B") == 2 and "fontsdir" not in built


def test_a_width_fit_keeps_the_whole_picture_over_its_own_blurred_fill_ur109(tmp_path):
    rules = shorts.rules_of({"fit": "width", "fill_blur": 40, "fill_dim": 0.5})
    cut = shorts.span(PLAN, CUT, rules)
    built = shorts.graph(cut, [], LOOK, rules, tmp_path / "a.ass", None, 16 / 9)
    assert "crop=ih*4/3" not in built and "[2:v]" not in built
    assert "[0:v]split[pic][fill]" in built and "boxblur=10:2" in built
    assert "black@0.5" in built and "s=1080x608" in built  # the band, 16:9 wide
    assert "drawbox=0:1128:1080:8" in built  # the lower rule under the band
    assert shorts.window(False, rules) == (0.0, 0.0, 1.0, 1.0)
    with pytest.raises(ValueError, match="fit is one of crop, width"):
        shorts.rules_of({"fit": "pad"})
    with pytest.raises(ValueError, match="fill_dim is 0 to 1"):
        shorts.rules_of({"fill_dim": 2})


def test_a_short_is_refused_for_a_long_title_wrong_hashtags_or_past_a_minute():
    rules = shorts.Rules()
    long = shorts.Cut(2, ("chapter-1",), ("sem número", "aqui"), "x" * 61, "")
    found = shorts.check(long, shorts.Span(0, 0, 70, 70 / 1.1), rules, ["#a", "#b"])
    assert {row["rule"]: row["severity"] for row in found} == {
        "title.length": "refuse",
        "tags.count": "refuse",
        "hook.number": "advise",
        "length.hard": "refuse",
    }
    ok = shorts.check(CUT, shorts.span(PLAN, CUT, rules), rules, ["#a", "#b", "#c"])
    assert [row["rule"] for row in ok] == ["length.feed"]  # 14 s: advised, not refused
    with pytest.raises(ValueError, match="title.length"):
        shorts.enforce(found)


def test_rules_look_and_cuts_refuse_what_they_do_not_know():
    assert shorts.rules_of({"speed": 1.2, "seconds": [15, 50]}).seconds == (15, 50)
    with pytest.raises(ValueError, match="has no sped"):
        shorts.rules_of({"sped": 1.2})
    with pytest.raises(ValueError, match="needs night"):
        shorts.look_of({"accent": "#ffffff"})
    with pytest.raises(ValueError, match="#RRGGBB"):
        shorts.look_of(
            {
                "night": "green",
                "accent": "#fff",
                "ink": "#000000",
                "title_font": "a",
                "text_font": "b",
            }
        )
    with pytest.raises(ValueError, match="two lines"):
        shorts.cuts_of(
            [{"n": 1, "takes": [], "hook": ["only"], "title": "", "text": ""}]
        )


def test_a_cut_ends_on_its_own_pointer_before_the_declarations_ur110(tmp_path):
    rows = [
        {"n": 1, "takes": ["a"], "hook": ["x", "1"], "title": "t", "text": "",
         "pointer": ["Onde jogar", "jogarei.com.br/jogo/1"]},
        {"n": 2, "start": 0, "length": 30, "hook": ["x", "2"], "title": "t",
         "text": "", "pointer": {"en": ["Play it", "jogarei.com.br/en/2"]}},
        {"n": 3, "takes": ["a"], "hook": ["x", "3"], "title": "t", "text": ""},
    ]  # fmt: skip
    own, by_language, plain = shorts.cuts_of(rows)
    spec = {"pointer": {"pt-BR": {"lead": "Tudo", "key": "no canal"}}}
    d = shorts.Declared(tmp_path, spec, shorts.Rules(), LOOK, [])
    assert shorts.pointer_of(d, "pt-BR", own) == ("Onde jogar", "jogarei.com.br/jogo/1")
    assert shorts.pointer_of(d, "en", by_language) == ("Play it", "jogarei.com.br/en/2")
    assert shorts.pointer_of(d, "pt-BR", by_language) == ("Tudo", "no canal")
    assert shorts.pointer_of(d, "pt-BR", plain) == ("Tudo", "no canal")
    with pytest.raises(ValueError, match="short 4's pointer is two lines"):
        shorts.cuts_of([{**rows[2], "n": 4, "pointer": ["only"]}])


NAMED = """
[shorts]
video = "program.mp4"
transcript = "program.words.json"
out = "shorts/{n:02d}-{name}"
tags = ["#a", "#b", "#c"]
[shorts.look]
night = "#000000"
accent = "#ffffff"
ink = "#111111"
title_font = "A"
text_font = "B"
[[shorts.cut]]
n = 1
name = "automobilista"
start = 0
length = 30
hook = ["x", "y"]
title = "t"
text = ""
"""


def test_a_cut_names_its_own_files_ur115(tmp_path):
    declaration = tmp_path / "video.toml"
    declaration.write_text(NAMED, encoding="utf-8")
    d = shorts.declared(declaration)
    (cut,) = d.cuts
    assert cut.name == "automobilista"
    out = d.path("out", n=cut.n, language="pt-BR", name=cut.name)
    assert out == tmp_path / "shorts/01-automobilista"


def test_a_name_out_asks_for_is_refused_where_a_cut_gives_none(tmp_path):
    declaration = tmp_path / "video.toml"
    declaration.write_text(NAMED.replace('name = "automobilista"\n', ""), "utf-8")
    with pytest.raises(ValueError, match=r"short 1 gives none; add name"):
        shorts.declared(declaration)


@pytest.mark.parametrize("name", ["a b", "../up", 3])
def test_a_cut_name_is_a_file_name(name):
    row = {"n": 1, "takes": ["a"], "hook": ["x", "y"], "title": "t", "text": ""}
    with pytest.raises(ValueError, match="short 1's name"):
        shorts.cuts_of([{**row, "name": name}])


def test_two_cuts_never_share_a_name():
    row = {"takes": ["a"], "hook": ["x", "y"], "title": "t", "text": "", "name": "a"}
    with pytest.raises(ValueError, match="share a name"):
        shorts.cuts_of([{**row, "n": 1}, {**row, "n": 2}])


def test_the_description_names_title_length_link_credits_notes_and_tags():
    text = shorts.description(
        CUT,
        "pt-BR",
        "https://youtu.be/x",
        ["#git", "#ia", "#dev"],
        ['- "Talk", Someone (https://y), CC BY'],
        "Narração gerada.",
    )
    assert text.startswith(
        f"Título ({len(CUT.title)} caracteres)\n{CUT.title}\n\nDescrição\nTexto."
    )
    assert "O vídeo completo: https://youtu.be/x" in text and text.endswith(
        "#git #ia #dev\n"
    )
    assert shorts.description(CUT, "en", "", ["#a"], [], "").startswith("Title (")
    assert shorts.used_sources(PLAN, shorts.span(PLAN, CUT, shorts.Rules())) == [
        "origin",
        "talk",
    ]


def test_the_encoded_short_is_held_to_length_loudness_peak_and_a_moving_end():
    spec = shorts.spec_text("demo", shorts.Rules())
    assert spec.startswith('asset = "demo"\n')
    assert 'measure = "video_loudness"\nmin = -15\nmax = -13' in spec
    assert 'measure = "video_frozen_end"\nmax = 0.5' in spec
    assert 'measure = "video_seconds"\nmax = 60' in spec


def test_a_short_past_its_measures_is_refused_naming_each_miss(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from urdido.providers import polyweave as provider

    asked = []

    def run(args, **options):
        asked.extend(args)
        return SimpleNamespace(
            returncode=0,
            stderr="",
            stdout=json.dumps(
                {
                    "passed": False,
                    "predicates": [
                        {
                            "measure": "video_seconds",
                            "value": 30.0,
                            "max": 60,
                            "passed": True,
                        },
                        {
                            "measure": "video_loudness",
                            "value": -19.2,
                            "min": -15,
                            "max": -13,
                            "passed": False,
                        },
                    ],
                }
            ),
        )

    monkeypatch.setattr(provider, "RUN", run)
    video = tmp_path / "shorts" / "demo-1.mp4"
    (video.parent / "work").mkdir(parents=True)
    with pytest.raises(ValueError, match="video_loudness is -19.2, held to -15 to -13"):
        shorts.measures(video, tmp_path, shorts.Rules())
    assert asked[3:10] == [
        "accept.check",
        "--spec",
        "shorts/work/demo-1.spec.toml",
        "--subject",
        "shorts/demo-1.mp4",
        "--root",
        str(tmp_path.resolve()),
    ]


def test_without_polyweave_the_short_says_it_went_unmeasured(tmp_path, capsys):
    pytest.importorskip("PIL")
    try:
        import polyweave  # noqa: F401
    except ImportError:
        assert shorts.measures(tmp_path / "a.mp4", tmp_path, shorts.Rules()) is None
        assert "unmeasured" in capsys.readouterr().err
    else:
        pytest.skip("polyweave is installed here")


def declaration(folder, plan=PLAN, title=CUT.title, rules=""):
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    (folder / "words").mkdir(exist_ok=True)
    for take in ("chapter-1", "chapter-1-result"):
        (folder / "words" / f"{take}.words.json").write_text(
            json.dumps({"words": WORDS}), encoding="utf-8"
        )
    (folder / "sources.json").write_text(
        json.dumps({"origin": {"title": "Origin", "url": "https://o"}}),
        encoding="utf-8",
    )
    file = folder / "video.toml"
    file.write_text(
        f"""
[shorts]
plan = "plan.json"
picture = "picture.mp4"
mix = "mix.wav"
words = "words/{{take}}.words.json"
out = "shorts/demo-short-{{n}}-{{language}}"
link = "https://youtu.be/full"
tags = ["#git", "#ia", "#dev"]
sources = "sources.json"
credit = "- {{title}} ({{url}})"
[shorts.rules]
seconds = [5, 55]
{rules}
[shorts.look]
night = "#0b1410"
accent = "#2BCB6B"
ink = "#111111"
title_font = "Arial"
text_font = "Arial"
[shorts.notes]
pt-BR = "Narração gerada."
[[shorts.cut]]
n = 1
takes = ["chapter-1", "chapter-1-result"]
hook = ["A Anthropic faz", "30 mil merges por dia"]
title = "{title}"
text = "Texto."
""",
        encoding="utf-8",
    )
    return file


def test_the_cli_check_reads_the_declaration_without_encoding(tmp_path, capsys):
    file = declaration(tmp_path)
    assert shorts.main([str(file), "--language", "pt-BR", "--check"]) == 0
    assert "1 pass" in capsys.readouterr().out
    assert shorts.main([str(file), "7", "--language", "pt-BR", "--check"]) == 1
    file = declaration(tmp_path, title="y" * 70)
    assert shorts.main([str(file), "--language", "pt-BR", "--check"]) == 1
    assert "title.length" in capsys.readouterr().err


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not on PATH")
@pytest.mark.parametrize("rules", ["", 'fit = "width"'])
def test_a_short_is_encoded_vertical_with_sound_and_its_description(tmp_path, rules):
    pytest.importorskip("PIL")
    plan = {
        **PLAN,
        "length": 9.0,
        "segments": [
            {"take": "chapter-1", "start": 1.0, "voice_at": 1.2, "voice": 2.0},
            {"take": "chapter-1-result", "start": 3.2, "voice_at": 3.3, "voice": 1.5},
        ],
        "shots": [{"src": "origin", "start": 0.0}],
        "callouts": [],
    }
    file = declaration(tmp_path, plan, rules=rules)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=s=640x360:r=30:d=6",
            "-pix_fmt",
            "yuv420p",
            str(tmp_path / "picture.mp4"),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=6",
            str(tmp_path / "mix.wav"),
        ],
        check=True,
    )
    assert shorts.main([str(file), "--language", "pt-BR"]) == 0
    video = tmp_path / "shorts" / "demo-short-1-pt-BR.mp4"
    probe = json.loads(
        subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(video),
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    picture = next(s for s in probe["streams"] if s["codec_type"] == "video")
    assert (picture["width"], picture["height"]) == (1080, 1920)
    assert any(s["codec_type"] == "audio" for s in probe["streams"])
    assert float(probe["format"]["duration"]) == pytest.approx(
        (4.8 + 0.35 - 1.0) / 1.1, abs=0.1
    )
    text = (tmp_path / "shorts" / "demo-short-1-pt-BR.txt").read_text(encoding="utf-8")
    assert "- Origin (https://o)" in text and "Narração gerada." in text


def test_a_fonts_folder_outside_the_declaration_is_handed_whole(tmp_path, monkeypatch):
    # UR114: the channel keeps its font once in its repo, beside no declaration.
    here, fonts = tmp_path / "cut", tmp_path / "repo" / "fonts"
    here.mkdir()
    fonts.mkdir(parents=True)
    ass = here / "work" / "short.ass"
    asked = {}

    def safe_area(root, subtitles, fonts=None):
        asked.update(subtitles=subtitles, fonts=fonts)
        return {"passed": True}

    monkeypatch.setattr("urdido.providers.safe_area", safe_area)
    monkeypatch.setattr("urdido.providers.available", lambda: True)
    folder = shorts.fonts_folder(here, "../repo/fonts")
    shorts.safe_area(ass, here, folder)
    assert asked == {"subtitles": "work/short.ass", "fonts": fonts.resolve().as_posix()}
    shorts.safe_area(ass, here, shorts.fonts_folder(here, str(fonts)))
    assert asked["fonts"] == fonts.resolve().as_posix()


def test_a_fonts_folder_inside_the_declaration_stays_relative(tmp_path):
    (tmp_path / "fonts").mkdir()
    assert shorts.given(shorts.fonts_folder(tmp_path, "fonts"), tmp_path) == "fonts"


def test_a_missing_fonts_folder_is_refused_naming_its_key(tmp_path):
    with pytest.raises(ValueError, match=r"\[shorts.look\] fonts = 'nowhere'"):
        shorts.fonts_folder(tmp_path, "nowhere")
