"""UR66: a bought take without its word times is named, with the command to fix it."""

import json
from pathlib import Path

import pytest

from urdido import declaration
from urdido.cache import file_hash
from urdido.narration_words import DECLARATION, LANGUAGE, command, unheard

SCRIPT = {
    "voice": "v",
    "model": "m",
    "intro": {"en": "Hello.", "pt-BR": "Olá."},
    "outro": {"en": "Bye.", "pt-BR": "Tchau."},
    "chapters": {"1": {"card": {"en": "One."}, "result": {"en": "Done."}}},
}


def folder(tmp_path):
    (tmp_path / "script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    toml = tmp_path / "video.toml"
    toml.write_text(
        '[video]\nname = "promo"\nlanguages = { en = "eng" }\n'
        '[narration]\nscript = "script.json"\ntakes = "narration"\n',
        encoding="utf-8",
    )
    takes = tmp_path / "narration" / "en"
    takes.mkdir(parents=True)
    return toml, takes


def bought(takes: Path, name: str, words_of: bytes | None = None) -> Path:
    take = takes / f"{name}.mp3"
    take.write_bytes(name.encode())
    if words_of is not None:
        heard = take.with_suffix(".words.json")
        sha = file_hash(take) if words_of == b"current" else "0" * 64
        heard.write_text(json.dumps({"sha256": sha, "words": []}), encoding="utf-8")
    return take


def test_the_command_names_the_declaration_and_the_take_language(tmp_path):
    take = tmp_path / "narration" / "pt-BR" / "intro.mp3"
    assert command(take, "promo/video.toml") == (
        "urdido words promo/video.toml --language pt-BR"
    )
    token = DECLARATION.set("demo/video.toml")
    try:
        assert command(take) == "urdido words demo/video.toml --language pt-BR"
    finally:
        DECLARATION.reset(token)


def test_the_command_names_the_language_of_the_build_not_the_folder(tmp_path):
    """UR133: a given take can lie in any folder, whose name is not a language."""
    take = tmp_path / "clips" / "voz" / "a.mp3"
    assert (
        command(take, "video.toml", "pt-BR")
        == "urdido words video.toml --language pt-BR"
    )
    token = LANGUAGE.set("pt-BR")
    try:
        assert command(take, "video.toml") == "urdido words video.toml --language pt-BR"
        assert "--language pt-BR" in str(_refusal(take))
    finally:
        LANGUAGE.reset(token)


def _refusal(take: Path) -> Exception:
    from urdido.keywords import word_record
    from urdido.sources.model import RecordingRefused

    take.parent.mkdir(parents=True, exist_ok=True)
    take.write_bytes(b"a")
    with pytest.raises(RecordingRefused) as refused:
        word_record(take)
    return refused.value


def test_a_given_take_elsewhere_names_the_language_and_the_record(tmp_path):
    toml, _ = folder(tmp_path)
    clips = tmp_path / "clips" / "voz"
    clips.mkdir(parents=True)
    (clips / "a.mp3").write_bytes(b"a")
    script = {**SCRIPT, "given": {"intro": {"en": str(clips / "a.mp3")}}}
    (tmp_path / "script.json").write_text(json.dumps(script), encoding="utf-8")
    resolve = declaration.resolver({}, toml)
    decl = {
        "video": {"languages": {"en": "eng"}},
        "narration": {"script": "script.json", "takes": "narration"},
    }
    record = clips / "a.words.json"
    assert unheard(decl, resolve, "video.toml") == [
        "en/a.mp3: no word times; run urdido words video.toml --language en"
        f" (it writes {record} beside the given take)"
    ]


def test_bought_takes_missing_or_stale_word_times_are_listed(tmp_path):
    toml, takes = folder(tmp_path)
    bought(takes, "intro")  # bought, never transcribed
    bought(takes, "outro", b"earlier")  # word times of an earlier take
    bought(takes, "chapter-1", b"current")
    resolve = declaration.resolver({}, toml)
    decl = {
        "video": {"languages": {"en": "eng"}},
        "narration": {"script": "script.json", "takes": "narration"},
    }
    found = unheard(decl, resolve, "video.toml")
    assert found == [
        "en/intro.mp3: no word times; run urdido words video.toml --language en",
        "en/outro.mp3: word times of an earlier take; "
        "run urdido words video.toml --language en",
    ]


def test_check_lists_them_and_still_passes(tmp_path, capsys):
    toml, takes = folder(tmp_path)
    bought(takes, "intro")
    assert declaration.main([str(toml)]) == 0
    said = capsys.readouterr().out
    assert "passes" in said
    assert f"words: en/intro.mp3: no word times; run urdido words {toml}" in said
