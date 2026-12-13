"""UR64: each cut is stamped with its inputs, and `urdido check` names a stale one."""

import argparse
import json
from types import SimpleNamespace

import pytest

from urdido import build as building
from urdido import declaration, stale
from urdido.build import Build
from urdido.errors import Refused

#: What every source kind's build reads beside its [source] (UR126).
NEEDS = (
    '[narration]\nscript="script.json"\ntakes="narration"\n'
    '[cards]\ndeclaration="cards.json"\nwords="w"\n'
)


def made(tmp_path, source: str = ""):
    toml = tmp_path / "video.toml"
    toml.write_text(
        '[video]\nname="promo"\nlanguages={en="eng"}\nfolders={en="en"}\n'
        + source
        + (NEEDS if "kind=" in source else ""),
        encoding="utf-8",
    )
    return toml, Build(toml, SimpleNamespace(language="en"))


def test_a_cut_stamp_holds_its_declarations_and_the_sources_its_plan_names(tmp_path):
    toml, build = made(tmp_path)
    take = tmp_path / "narration" / "en" / "intro.mp3"
    take.parent.mkdir(parents=True)
    take.write_bytes(b"take")
    built = build.parts / "scene-0.mp4"
    built.write_bytes(b"derived")
    build.note_inputs(
        {"spoken": {"en": [{"file": str(take)}]}, "pieces": [{"file": str(built)}]}
    )
    stamp = json.loads(build.write_stamp("short:c1").read_text("utf-8"))
    files = {row["file"] for row in stamp["inputs"]}
    assert str(take.resolve()) in files and str(toml.resolve()) in files
    assert str(built.resolve()) not in files  # what the build made is not an input
    assert stamp["cut"] == "short:c1"
    build.write_stamp("full")
    assert sorted(p.name for p in stale.stamps(build.parts)) == [
        "promo.en.full.json",
        "promo.en.short-c1.json",
    ]


def test_check_names_a_cut_built_before_its_scenes_changed(tmp_path, capsys):
    toml, build = made(tmp_path)
    scene = tmp_path / "scenes" / "intro.webm"
    scene.parent.mkdir()
    scene.write_bytes(b"first take of the scene")
    build.note_inputs({"pieces": [{"source": str(scene)}]})
    build.write_stamp("short:c1")
    assert declaration.main([str(toml)]) == 0
    assert "stale" not in capsys.readouterr().out
    scene.write_bytes(b"filmed again")
    assert declaration.main([str(toml)]) == 0
    said = capsys.readouterr().out
    assert (
        "stale: short:c1 (en)" in said and "older than its inputs: intro.webm" in said
    )
    scene.unlink()
    assert "intro.webm (gone)" in "\n".join(stale.stale(build.parts, "promo"))


def options(**values):
    return argparse.Namespace(
        **{**building.OPTIONS, "declaration": "", "language": "en", **values}
    )


@pytest.mark.parametrize(
    ("source", "cut", "allowed"),
    [
        ('[source]\nkind="explainer"\nshots="shots.json"\n', "chapter:2", "full"),
        (
            '[source]\nkind="chaptered"\nfolder="s"\nrecording="s.webm"\nchapters=3\n',
            "chapter:4",
            "full, chapter:1, chapter:2, chapter:3",
        ),
        ('[source]\nkind="scenes"\nlisting="cenas.json"\n', "short:c1", "full"),
    ],
)
def test_a_cut_the_source_does_not_build_is_refused_by_name(
    tmp_path, source, cut, allowed
):
    _, build = made(tmp_path, source)
    with pytest.raises(Refused, match=f"has no cut {cut}; it builds {allowed}"):
        building.refuse_cut(build, options(cut=cut))


def test_a_cut_is_current_while_its_inputs_and_outputs_are_unchanged(tmp_path):
    _, build = made(tmp_path)
    scene = tmp_path / "intro.webm"
    scene.write_bytes(b"scene")
    output = build.out / "promo.en.mp4"
    output.write_bytes(b"cut")
    build.note_inputs({"source": str(scene)})
    build.checked.append(str(output))
    build.write_stamp("full")
    assert stale.current(build.parts, "promo", "en", "full")
    assert not stale.current(build.parts, "promo", "en", "short:c1")  # never built
    output.unlink()
    assert not stale.current(build.parts, "promo", "en", "full")
    output.write_bytes(b"cut")
    scene.write_bytes(b"filmed again")
    assert not stale.current(build.parts, "promo", "en", "full")


def test_every_cut_builds_each_one_and_skips_the_current(tmp_path, monkeypatch):
    (tmp_path / "shorts.json").write_text(
        json.dumps({"cuts": {"c1": {}, "c2": {}}}), encoding="utf-8"
    )
    toml, build = made(
        tmp_path,
        '[source]\nkind="scenes"\nlisting="cenas.json"\n'
        '[shorts]\ndeclaration="shorts.json"\n',
    )
    monkeypatch.setattr(
        stale, "current", lambda parts, name, language, cut: cut == "short:c1"
    )
    built = []
    monkeypatch.setattr(building, "run", lambda one, a: built.append(a.cut) or 0)
    assert building.every_cut(build, options(cut="all", declaration=str(toml))) == 0
    assert built == ["full", "short:c2"]


def test_every_cut_takes_no_draft_flag(tmp_path):
    _, build = made(tmp_path)
    with pytest.raises(Refused, match="drop --plan"):
        building.refuse_cut(build, options(cut="all", plan=True))


def test_shorts_are_not_cut_from_a_stale_long_cut(tmp_path):
    from urdido import shorts

    toml, build = made(tmp_path)
    take = tmp_path / "intro.mp3"
    take.write_bytes(b"take")
    output = build.out / "promo.en.mp4"
    output.write_bytes(b"cut")
    build.note_inputs({"file": str(take)})
    build.checked.append(str(output))
    build.write_stamp("full")
    shorts.refuse_stale(toml, "en")  # current: nothing refused
    take.write_bytes(b"bought again")
    with pytest.raises(ValueError, match="the en long cut is older than its inputs"):
        shorts.refuse_stale(toml, "en")


def test_a_scenes_short_is_known_from_its_selection(tmp_path):
    (tmp_path / "shorts.json").write_text(
        json.dumps({"cuts": {"c1": {"chapters": ["1"]}}}), encoding="utf-8"
    )
    _, build = made(
        tmp_path,
        '[source]\nkind="scenes"\nlisting="cenas.json"\n'
        '[shorts]\ndeclaration="shorts.json"\n',
    )
    assert building.cuts_of(build) == ["full", "short:c1"]
    building.refuse_cut(build, options(cut="short:C1"))
    with pytest.raises(Refused, match="no cut short:c2"):
        building.refuse_cut(build, options(cut="short:c2"))
