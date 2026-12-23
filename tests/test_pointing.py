"""UR92: a sentence that points at the picture needs footage pinned to a word of it."""

import json

from urdido import pointing

SCRIPT = {
    "intro": {"pt": "Cara, olha o tamanho desse bicho! O jogo sai hoje."},
    "chapters": {},
    "outro": {"pt": "Ó o preço. Até mais."},
}


def shots(intro=(), outro=()):
    return {
        "segments": [
            {"take": "intro", "shots": [{"src": "a", **s} for s in intro]},
            {"take": "outro", "shots": [{"src": "b", **s} for s in outro]},
        ]
    }


def test_a_pointing_sentence_without_a_pinned_word_is_named():
    assert pointing.words_for({}, "pt-BR") == pointing.DEFAULTS["pt"]
    found = pointing.unpinned(SCRIPT, shots(), "pt")
    assert [(r["take"], r["word"]) for r in found] == [
        ("intro", "olha"),
        ("outro", "ó"),
    ]
    assert found[0]["sentence"] == "Cara, olha o tamanho desse bicho!"


def test_a_moment_on_any_word_of_the_sentence_pins_it():
    pinned = shots(
        intro=[{"moment": 41.5, "word": "bicho"}],
        outro=[{"moment": 3.0, "word": {"text": "preco", "occurrence": 1}}],
    )
    assert pointing.unpinned(SCRIPT, pinned, "pt") == []
    # A moment on a word of another sentence does not pin this one.
    elsewhere = shots(intro=[{"moment": 2.0, "word": "jogo"}])
    assert [r["take"] for r in pointing.unpinned(SCRIPT, elsewhere, "pt")] == [
        "intro",
        "outro",
    ]


def test_a_plain_o_is_not_a_pointing_o_and_the_script_can_change_the_list():
    assert pointing.pointer("O jogo sai hoje.", pointing.DEFAULTS["pt"]) is None
    assert pointing.pointer("Then check out the map.", pointing.DEFAULTS["en"]) == (
        "check out"
    )
    assert pointing.pointer("Now look at the map.", pointing.DEFAULTS["en"]) == "look"
    assert pointing.pointer("Change the shots or the look.", ["look"]) is None
    quiet = {**SCRIPT, "pointing": {"pt": []}}
    assert pointing.unpinned(quiet, shots(), "pt") == []
    assert pointing.words_for({}, "fr") == []


def test_check_refuses_an_explainer_sentence_left_unpinned(tmp_path):
    from urdido.declaration import check_side_files

    (tmp_path / "script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    (tmp_path / "shots.json").write_text(json.dumps(shots()), encoding="utf-8")
    decl = {
        "video": {"languages": {"pt": "pt-BR"}},
        "narration": {"script": "script.json"},
        "source": {"kind": "explainer", "shots": "shots.json"},
    }
    found = [
        p
        for p in check_side_files(decl, lambda declared: tmp_path / declared)
        if "pins a footage moment" in p
    ]
    assert len(found) == 2 and "'olha'" in found[0] and "(pt)" in found[0]
    # UR137: a voice-only reading (prepare) builds no cut, so nothing is refused.
    quiet = check_side_files(decl, lambda declared: tmp_path / declared, footage=False)
    assert not [p for p in quiet if "pins a footage moment" in p]


def test_a_voice_only_build_reads_a_pointing_line_a_cut_build_refuses(tmp_path):
    # UR137: prepare opens the declaration voice-only; a build of the cut still refuses.
    from types import SimpleNamespace

    import pytest

    from urdido.build import Build
    from urdido.errors import DeclarationError

    (tmp_path / "script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    (tmp_path / "shots.json").write_text(
        json.dumps({"title": "TV", "segments": []}), "utf-8"
    )
    declaration = tmp_path / "video.toml"
    declaration.write_text(
        '[video]\nname="tv"\nlanguages={pt="por"}\nfolders={pt="pt"}\n'
        '[source]\nkind="explainer"\nshots="shots.json"\n'
        '[narration]\nscript="script.json"\ntakes="narration"\n',
        encoding="utf-8",
    )
    args = {"language": "pt", "plan": True, "cards": False}
    Build(declaration, SimpleNamespace(**args, voice_only=True))
    with pytest.raises(DeclarationError, match="pins a footage moment"):
        Build(declaration, SimpleNamespace(**args))
