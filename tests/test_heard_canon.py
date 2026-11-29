"""UR88: heard and written words read alike before they are compared."""

from urdido.heard import canon, compare


def timed(text):
    return [
        {"text": w, "start": i * 0.5, "end": i * 0.5 + 0.4}
        for i, w in enumerate(text.split())
    ]


def tokens(text):
    return [t for t, _ in canon(text.split())]


def test_numbers_written_and_spoken_read_alike():
    assert tokens("R$ 1,74") == tokens("um real e setenta e quatro") == ["1", "74"]
    assert tokens("90%") == tokens("noventa por cento") == ["90", "%"]
    assert tokens("R$ 99,00") == tokens("noventa e nove reais") == ["99"]
    assert tokens("2020") == tokens("dois mil e vinte")


def test_roman_numerals_and_spelled_letters_read_alike():
    assert tokens("século XIX") == tokens("século dezenove")
    assert tokens("Barro F25") == tokens("Barro efe vinte e cinco")


def test_the_false_alarms_of_the_radar_pass():
    line = "Barro F25, um jogo do século XIX, caiu pra R$ 9,90."
    heard = timed(
        "barro efe vinte e cinco um jogo do século dezenove "
        "caiu pra nove reais e noventa"
    )
    found = compare(line, heard)
    assert found == {"refused": [], "missing": [], "added": []}


def test_a_name_heard_in_a_refused_form_is_refused_with_its_second():
    lexicon = {"Dolmen": {"heard": ["Dólmen"], "refused": ["Domem"]}}
    found = compare("O Dolmen chegou.", timed("o Domem chegou"), lexicon=lexicon)
    assert [(r["word"], r["heard"], r["at"]) for r in found["refused"]] == [
        ("Dolmen", "Domem", 0.5)
    ]
    assert (
        compare("O Dolmen chegou.", timed("o Dólmen chegou"), lexicon=lexicon)[
            "refused"
        ]
        == []
    )


def test_a_wrong_phrase_is_named_word_by_word():
    found = compare("nem dá dois reais", timed("e ainda R$ 2,00"))
    assert [r["word"] for r in found["missing"]] == ["nem", "dá"]
    # A word is shown with the currency sign heard after it, which reads as nothing.
    assert [r["word"] for r in found["added"]] == ["e", "ainda R$"]
