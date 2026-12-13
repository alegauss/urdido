"""UR128: the side files are in the reference, and the cards' colours and words have a
shape the code that paints them agrees with."""

import json
import re
from pathlib import Path

from urdido import declaration
from urdido.declaration import CARD_COLORS, CARD_WORDS, check_side_files

HTML = Path(declaration.__file__).parent / "cards" / "html.py"
SCENES = Path(declaration.__file__).parent / "assemble" / "scenes.py"


def test_every_colour_the_cards_paint_is_declared_and_no_other():
    painted = set(re.findall(r"c\['(\w+)'\]", HTML.read_text(encoding="utf-8")))
    assert painted == set(CARD_COLORS)


def test_every_word_a_card_prints_is_documented():
    code = HTML.read_text(encoding="utf-8") + SCENES.read_text(encoding="utf-8")
    printed = set(re.findall(r"""\b(?:words|w)(?:\[['"]|\.get\(")(\w+)['"]""", code))
    assert printed <= set(CARD_WORDS)


def test_a_misspelled_colour_is_refused_with_the_nearest_name(tmp_path):
    cards = {
        "theme": {
            "colors": {"accnet": "#0f0"},
            "fonts": {"dir": ".", "display": {"files": {}}, "text": {"file": "t"}},
        }
    }
    (tmp_path / "cards.json").write_text(json.dumps(cards), encoding="utf-8")
    found = check_side_files(
        {"cards": {"declaration": "cards.json"}}, lambda f: tmp_path / f
    )
    assert len(found) == 1 and "accnet" in found[0] and "accent" in found[0]


def test_the_reference_documents_each_side_file():
    text = declaration.reference()
    assert "\n## The side files\n" in text
    for title, _, _ in declaration.SIDE_FILES:
        assert f"\n### {title}\n" in text
    assert "- `tryLinks`: the closing card's links" in text
    assert "  - `colors`\n    - `text`: a text" in text
