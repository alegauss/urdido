"""UR88: heard and written words read alike before they are compared."""

import pytest

from urdido.heard import canon, compare, level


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


NONE = {"refused": [], "missing": [], "added": []}


@pytest.mark.parametrize(
    ("written", "said"),
    [
        ("estilingue", "stilingue"),
        ("leite", "leiti"),
        ("primeiro", "primero"),
        ("inteiro", "intero"),
        ("caixa", "caxa"),
        ("roubado", "robado"),
        ("preferido", "priferido"),
        ("estava", "tava"),
    ],
)
def test_portuguese_as_spoken_passes_unless_exact_ur153(written, said):
    assert compare(f"O {written} dela", timed(f"o {said} dela")) == NONE
    exact = compare(f"O {written} dela", timed(f"o {said} dela"), level="exact")
    assert [r["word"] for r in exact["missing"]] == [written]
    assert [r["word"] for r in exact["added"]] == [said]


@pytest.mark.parametrize(
    ("written", "said"),
    [
        ("jogou", "jogo"),
        ("filha", "fila"),
        ("sonho", "sono"),
        ("escolhe", "escolha"),
        ("escolha", "escola"),
        ("entra", "entre"),
        ("caça", "casa"),
        ("português", "portuguê"),
        ("falar", "fala"),
    ],
)
def test_another_word_is_never_a_natural_variation_ur153(written, said):
    assert compare(f"O {written} dela", timed(f"o {said} dela"))["missing"]


def test_exact_still_reads_numbers_and_the_scripts_own_forms_ur153():
    lexicon = {"Aidan": {"also": ["Aiden"]}}
    line, take = "Aidan, 25 jogos", timed("Aiden vinte e cinco jogos")
    assert compare(line, take, lexicon=lexicon, level="exact") == NONE


def test_the_level_is_the_scripts_and_reductions_are_portuguese_ur153():
    assert level({}, "pt") == level({"exactness": "natural"}, "pt-BR") == "natural"
    assert level({}, "en") == "alike"
    assert level({"exactness": "exact"}, "pt") == "exact"
    assert compare("the house", timed("the hose"), level="alike")["missing"]


@pytest.mark.parametrize("level", ["natural", "exact"])
def test_decimals_and_3d_read_as_they_are_said_ur155(level):
    line = "Um jogo três dê, nota quatro vírgula oito de cinco."
    assert compare(line, timed("um jogo 3D, nota 4,8 de 5"), level=level) == NONE
    assert tokens("vinte vírgula cinco") == tokens("20,5") == ["20", "5"]
    wrong = compare(line, timed("um jogo 3D, nota 4,9 de 5"), level=level)
    assert [r["word"] for r in wrong["missing"]] == ["oito"]
    # a comma said outside a number stays a word
    assert tokens("a vírgula certa") == ["a", "virgula", "certa"]
