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
        "scenes": 'listing = "cenas.json"',  # UR126: and [video] folders
        "chaptered": 'folder = "s"\nrecording = "s.webm"\nchapters = 1',
    }[kind]
    toml.write_text(
        '[video]\nname = "promo"\nlanguages = { "pt-BR" = "por", en = "eng" }\n'
        'folders = { "pt-BR" = "pt", en = "en" }\n'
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


def test_cards_without_words_are_refused_where_the_kind_draws_from_them(tmp_path):
    toml = folder(tmp_path, cards={"theme": {}})
    assert any(
        "cards have no words table; a scenes video" in p for p in check_file(toml)
    )
    assert languages.cards({"theme": {}}, "c.json", None, ["en"], "illustrated") == []
    assert languages.cards({"theme": {}}, "c.json", None, ["en"], "chaptered")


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


def test_one_rule_reads_every_table_by_language():
    table = {"pt": "Olá", "en": "Hello", "_": "a note"}
    assert languages.in_language("plain", "en", "title") == "plain"
    assert languages.in_language(table, "en", "title") == "Hello"
    assert languages.in_language(table, "pt-BR", "title") == "Olá"  # its base
    with pytest.raises(
        languages.LanguageMissing, match=r"\[source\]: folder has no es"
    ):
        languages.in_language(table, "es", "folder", "[source]")
    assert languages.in_language(table, "es", "notes", required=False) is None
    assert languages.lacking({"pt": 1}, ["pt-BR", "en"]) == ["en"]


def chaptered(folder=None, **source):
    return {
        "video": {"name": "demo", "languages": {"pt-BR": "por", "en": "eng"}},
        "narration": {"script": "script.json", "takes": "narration"},
        "cards": {"declaration": "cards.json"},
        "source": {
            "kind": "chaptered",
            "folder": folder if folder is not None else "story",
            "recording": "story.webm",
            "chapters": 2,
            **source,
        },
    }


def test_a_recording_folder_may_be_one_per_language_ur72():
    per_language = {"pt-BR": "story-pt-BR", "en": "story-en"}
    assert check(chaptered()) == []
    assert check(chaptered(per_language, newer_than={"pt-BR": [], "en": []})) == []
    assert "video.toml [source]: folder has no en" in check(
        chaptered({"pt-BR": "story-pt-BR"})
    )
    assert any("is a text, or a table" in p for p in check(chaptered({"en": 3})))
    assert any(
        "record_command is a text" in p for p in check(chaptered(record_command=["x"]))
    )


def test_check_refuses_a_language_folder_holding_another_language(tmp_path):
    for name, recorded in (("story-pt-BR", "pt-BR"), ("story-en", "pt-BR")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "chapters.json").write_text(
            json.dumps({"language": recorded, "record": True, "chapters": []}),
            encoding="utf-8",
        )
    decl = chaptered({"pt-BR": "story-pt-BR", "en": "story-en"})
    (problem,) = languages.recordings(decl, lambda declared: tmp_path / declared)
    assert "the en recording folder holds a pt-BR recording" in problem
    assert languages.recordings(chaptered("story-en"), lambda d: tmp_path / d) == []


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
