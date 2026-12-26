"""A bought take heard back against its line (UR13)."""

import pytest

from urdido.heard import compare, message, plain, tokens


def timed(*texts):
    return [{"text": t, "start": float(i), "end": i + 0.8} for i, t in enumerate(texts)]


LINE = "[calm] Agentes de IA publicam 2.500 páginas."
PRONOUNCE = {"IA": "iá"}


def test_a_mapped_word_heard_as_its_sound_passes():
    found = compare(
        LINE, timed("Agentes", "de", "iá", "publicam", "2500", "páginas."), PRONOUNCE
    )
    assert found == {"refused": [], "missing": [], "added": []}


def test_a_mapped_word_heard_wrong_refuses_the_take_with_its_second():
    found = compare(
        LINE, timed("Agentes", "de", "Ída", "publicam", "2500", "páginas"), PRONOUNCE
    )
    assert found["refused"] == [{"word": "IA", "at": 2.0, "heard": "Ída"}]
    assert message("intro", found) == "intro: 'IA' heard as 'Ída' at 2 s"


def test_a_dropped_mapped_word_is_refused_too():
    found = compare(
        LINE, timed("Agentes", "de", "publicam", "2500", "páginas"), PRONOUNCE
    )
    assert found["refused"] == [{"word": "IA", "at": 2.0, "heard": "nothing"}]


def test_other_differences_are_reported_not_refused():
    found = compare(
        LINE, timed("Agentes", "de", "IA", "já", "publicam", "páginas"), PRONOUNCE
    )
    assert found["refused"] == []
    assert found["missing"] == [{"word": "2.500", "at": 5.0}]
    assert found["added"] == [{"word": "já", "at": 3.0}]


def test_a_mapped_word_heard_as_its_own_parts_passes_ur62():
    # japode/wordpress2's chapter 1: the voice says "B2 CafeLog" for b2/cafelog.
    line = "O programa era o b2/cafelog, criado pelo Michel."
    pronounce = {"b2/cafelog": "bê dois café log"}
    words = timed(
        "O", "programa", "era", "o", "B2", "CafeLog,", "criado", "pelo", "Michel."
    )
    assert compare(line, words, pronounce) == {
        "refused": [],
        "missing": [],
        "added": [],
    }
    # Said wrong, it is still refused, and named with what was heard in its place.
    wrong = timed(
        "O", "programa", "era", "o", "B2", "Catalog", "criado", "pelo", "Michel."
    )
    refused = compare(line, wrong, pronounce)["refused"]
    assert refused == [{"word": "b2/cafelog,", "at": 4.0, "heard": "B2 Catalog"}]


def test_words_compare_without_case_accents_punctuation_or_separators():
    assert plain("Páginas.") == "paginas"
    assert plain("2.500") == plain("2500") == "2500"
    assert tokens("[excited] Olá, mundo!") == ["Olá,", "mundo!"]


def test_a_word_split_at_its_hyphen_is_one_word_ur143():
    line = "Começa o Bate-papo, bem-vindo!"
    said = timed("Começa", "o", "bate", "-papo,", "bem", "-vindo!")
    assert compare(line, said) == {"refused": [], "missing": [], "added": []}
    # Two words of the line that would join into a third stay two.
    apart = compare("Sem fim, semfim.", timed("Sem", "fim,", "semfim."))
    assert apart["missing"] == apart["added"] == []


def said(text):
    return [{"text": w, "start": i * 0.4} for i, w in enumerate(text.split())]


def test_a_sound_of_several_words_claims_no_word_of_other_lines_ur144():
    """`F25` read as "efe vinte e cinco" turned every "e" of every line into it."""
    spell = {"F25": "efe vinte e cinco", "Grimhold": "Grím Rôuld"}
    line = "O sangue acaba, e o jogo é bom."
    assert not any(compare(line, said(line), spell).values())
    line = "O F25 é novo e bom."
    assert not any(compare(line, said(line), spell).values())
    line = "Joga Grimhold e volta."
    spoken = said("Joga Grim Rould e volta.")
    assert not any(compare(line, spoken, spell).values())
    wrong = compare(line, said("Joga Grisalho e volta."), spell)
    assert [r["word"] for r in wrong["refused"]] == ["Grimhold"]


def test_spoken_portuguese_written_in_full_is_the_same_word_ur145():
    line = "Tá na hora, pra limpar o lago num barco e ir pro forno."
    spoken = "Está na hora, para limpar o lago em um barco e ir para o forno."
    assert not any(compare(line, said(spoken)).values())
    assert not any(compare(spoken, said(line)).values())


def test_a_price_split_at_its_comma_is_the_same_price_ur148():
    line = "Sai por um e noventa e dois, noventa e quatro por cento mais barato."
    for spoken in ("Sai por 1 ,92 ,94 % mais barato.", "Sai por 1,92 94% mais barato."):
        assert not any(compare(line, said(spoken)).values())


@pytest.mark.parametrize(
    "written, came",
    [
        ("Fuska", "fuzca"),
        ("hordas", "ordas"),
        ("cerejeiras", "serejeiras"),
        ("preços", "pressos"),
        ("Capytales", "capitales"),
        ("de graça", "degraça"),
    ],
)
def test_another_spelling_of_the_same_sound_is_the_same_word_ur149(written, came):
    line, spoken = f"Hoje tem {written} aqui.", f"Hoje tem {came} aqui."
    assert not any(compare(line, said(spoken)).values())


@pytest.mark.parametrize(
    "written, came",
    [
        ("caça", "casa"),
        ("escolhe", "escolha"),
        ("entra", "entre"),
        ("mais", "mas"),
        ("plataforma", "forma"),
        ("português", "portuguê"),
    ],
)
def test_a_word_said_wrong_is_still_a_difference_ur149(written, came):
    line, spoken = f"Hoje tem {written} aqui.", f"Hoje tem {came} aqui."
    assert compare(line, said(spoken))["missing"]


def test_an_also_form_passes_and_refuses_no_other_ur151():
    also = {"Ubermosh": {"also": ["o bermos"]}}
    line = "Joga Ubermosh hoje."
    assert not any(compare(line, said("Joga o bermos hoje."), {}, also).values())
    other = compare(line, said("Joga ubernoxe hoje."), {}, also)
    assert not other["refused"] and other["missing"]
