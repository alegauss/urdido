"""UR65: a table keyed by language carries every language the video declares."""

import json
from types import SimpleNamespace

import pytest

from urdido import languages
from urdido.build import Build
from urdido.declaration import check, check_file
from urdido.errors import DeclarationError

SCRIPT = {
    "voice": "v",
    "model": "m",
    "intro": {"pt-BR": "Olá.", "en": "Hello."},
    "outro": {"pt-BR": "Tchau.", "en": "Bye."},
    "chapters": {
        "1": {"title": {"pt-BR": "Instalar"}, "card": {"pt-BR": "x", "en": "y"}}
    },
}


def folder(tmp_path, kind="scenes", script=SCRIPT, cards=None, extra=""):
    (tmp_path / "script.json").write_text(json.dumps(script), encoding="utf-8")
    (tmp_path / "cards.json").write_text(
        json.dumps(cards or {"theme": {}, "words": {"pt-BR": {"brand": "b"}}}),
        encoding="utf-8",
    )
    toml = tmp_path / "video.toml"
    needs = {
        "scenes": 'listing = "cenas.json"',
        "chaptered": 'folder = "s"\nrecording = "s.webm"\nchapters = 1',
    }[kind]
    toml.write_text(
        '[video]\nname = "promo"\nlanguages = { "pt-BR" = "por", en = "eng" }\n'
        f'[source]\nkind = "{kind}"\n{needs}\n'
        '[narration]\nscript = "script.json"\ntakes = "narration"\n'
        '[cards]\ndeclaration = "cards.json"\n' + extra,
        encoding="utf-8",
    )
    return toml


def test_check_names_the_cards_and_the_script_lacking_a_declared_language(tmp_path):
    problems = check_file(folder(tmp_path))
    assert any(p.endswith("cards.json: cards words have no en") for p in problems)
    assert any(p.endswith("script.json: chapter 1 title has no en") for p in problems)
    assert len(problems) == 2


def test_the_build_gives_the_same_refusal_instead_of_a_key_error(tmp_path):
    toml = folder(tmp_path)
    with pytest.raises(DeclarationError, match="cards words have no en"):
        Build(toml, SimpleNamespace(language="en"))


def test_a_words_set_is_read_where_cards_name_one(tmp_path):
    cards = {"theme": {}, "words": {"story": {"pt-BR": {}, "en": {}}}}
    toml = folder(tmp_path, cards=cards, extra='words = "story"\n')
    assert not any("cards" in p for p in check_file(toml))
    toml = folder(tmp_path, cards=cards, extra='words = "developer"\n')
    assert any("have no set developer" in p for p in check_file(toml))


def test_a_chaptered_title_falls_back_to_the_recording_and_is_not_required(tmp_path):
    cards = {"theme": {}, "words": {"pt-BR": {}, "en": {}}}
    assert check_file(folder(tmp_path, kind="chaptered", cards=cards)) == []


def test_an_optional_table_is_checked_only_where_given_and_notes_are_not_languages():
    script = {
        **SCRIPT,
        "introTitle": {"pt-BR": "Abertura"},
        "chapters": {"1": {"title": {"pt-BR": "a", "en": "b", "_": "note"}}},
    }
    assert languages.script(script, "script.json", ["pt-BR", "en"]) == []


def test_the_declaration_own_tables_are_checked():
    decl = {
        "video": {
            "name": "promo",
            "languages": {"pt-BR": "por", "en": "eng"},
            "folders": {"pt-BR": "pt"},
        },
        "thumbnail": {"title": {"pt-BR": "T", "en": "T"}},
        "anchors": {
            "intro": [
                {"mark": "console", "take": "intro", "word": {"pt-BR": "Aí"}},
                {"mark": "setup", "take": "intro", "word": "console"},
            ]
        },
    }
    problems = check(decl)
    assert "video.toml [video]: folders has no en" in problems
    assert "video.toml [anchors] intro: the word of mark console has no en" in problems
    assert len(problems) == 2
