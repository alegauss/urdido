"""UR82: a claim's value is the number the narration says at its anchor."""

from urdido.claims import digits, value_heard

WORDS = [
    {"text": "Hades", "start": 0.0, "end": 0.4},
    {"text": "caiu", "start": 0.5, "end": 0.7},
    {"text": "pra", "start": 0.7, "end": 0.8},
    {"text": "47,90", "start": 0.9, "end": 1.5},
    {"text": "reais.", "start": 1.5, "end": 1.9},
]


def test_a_value_is_read_by_its_digits():
    assert digits("R$ 47,90") == digits("47.90") == "4790"


def test_the_number_said_at_the_anchor_matches_the_value():
    assert value_heard(WORDS, 0.5, "R$ 47,90", "Hades caiu pra 47,90 reais.") is None


def test_a_card_that_disagrees_with_the_voice_is_named():
    wrong = value_heard(WORDS, 0.5, "R$ 39,90", "Hades caiu pra 47,90 reais.")
    assert "says 'caiu pra 47,90 reais.' at the anchor, not the value R$ 39,90" in wrong


def test_a_number_spelled_out_is_read_from_the_script_line():
    spelled = [
        {"text": w, "start": i * 0.3, "end": i * 0.3 + 0.2}
        for i, w in enumerate(["caiu", "pra", "quarenta", "e", "sete", "reais"])
    ]
    assert value_heard(spelled, 0.0, 47, "Caiu pra 47 reais.") is None
    assert "neither the narration nor its line" in value_heard(
        spelled, 0.0, 39, "Caiu pra 47 reais."
    )


def test_a_claim_card_enters_at_its_anchor_word_in_the_frame():
    from urdido.claims import card_ass

    report = {
        "claims": [
            {
                "take": "chapter-1",
                "take_seconds": 0.9,
                "value": "R$ 47,90",
                "card": {
                    "title": "Hades",
                    "old": "R$ 79,90",
                    "change": "-40%",
                    "note": "29/11",
                },
            },
            {"take": "chapter-2", "take_seconds": None, "value": "1", "card": {}},
            {"take": "chapter-1", "take_seconds": 0.5, "value": "9"},  # no card
        ]
    }
    placed = [{"file": "en/chapter-1.mp3", "at": 10.0}]
    ass = card_ass(report, placed, 1080, 1920)
    events = [line for line in ass.splitlines() if line.startswith("Dialogue")]
    assert len(events) == 4
    assert all(",0:00:10.90,0:00:14.40," in line for line in events)
    assert "{\\s1}R$ 79,90{\\s0} -40%" in ass
    assert "PlayResY: 1920" in ass and "R$ 47,90" in ass
    assert card_ass({"claims": []}, placed, 1920, 1080) is None


def test_a_value_without_a_number_or_an_unplaced_anchor_is_named():
    assert "holds no number" in value_heard(WORDS, 0.5, "grátis", "")
    assert "not in the take's word times" in value_heard(WORDS, 9.9, 47, "")
