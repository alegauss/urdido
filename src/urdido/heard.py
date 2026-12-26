"""What a bought take says, heard back against its line (UR13).

`pronounce` changes what is sent to the voice; this listens to what came back. A take's
transcript (`<take>.words.json`, written on purchase) is aligned with the line's words:

- each word the pronounce map names must be heard where the line has it, spelled as
  written or as the map sounds it (`IA` or `iá`); a take where it is missing or heard as
  something else (`Ída`) is refused, with the second it should have been said;
- words missing from the take or added to it are reported with their seconds, for a
  person to judge, since a transcript writes numbers and names its own way.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

TAG = re.compile(r"\[[^\]]*\]")


def plain(word: str) -> str:
    """A word as two spellings of it compare: casefolded, unaccented, no punctuation,
    and a number without its thousands separators."""
    folded = unicodedata.normalize("NFKD", word.casefold())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    if re.fullmatch(r"[\d.,]+", folded):
        return re.sub(r"[.,](?=\d{3}\b)", "", folded).rstrip(".,")
    return re.sub(r"[^\w]", "", folded)


#: UR153: how close a take must be to its line, a script's `exactness`.
EXACTNESS = ("natural", "exact")

#: What spoken Portuguese drops or closes, on top of a word's `sound` (UR153):
#: `estilingue` said "stilingue", `primeiro` "primero", `caixa` "caxa", `roubado`
#: "robado". A final `ou` stays, or `jogou` would pass for `jogo`.
REDUCED = (
    (r"^es(?=[^aeiou])", "s"),
    (r"ei(?=[rxj])", "e"),
    (r"ai(?=x)", "a"),
    (r"ou(?=.)", "o"),
)


def level(script: dict, language: str) -> str:
    """How a script's takes in a language are compared: `exact`, letter by letter;
    `natural`, Portuguese as it is spoken; `alike`, another language, where only two
    spellings of one sound are the same word."""
    if script.get("exactness") == "exact":
        return "exact"
    return "natural" if language.casefold().startswith("pt") else "alike"


def sound(token: str, raw: str = "", reduced: bool = False) -> str:
    """How a word of four letters or more is said, near enough for two spellings of one
    sound to compare (UR149): `Fuska` and `fuzca`, `hordas` and `ordas`. A short word,
    a number and a word whose letters say something else (`caça`, `casa`) stay apart.
    `raw` is the word as written, for the cedilla `plain` takes off; `reduced` also
    takes what speech drops (`REDUCED`), and in a long word an unstressed e as i and
    o as u (`preferido`, "priferido")."""
    if len(token) < 4 or not token.isalpha():
        return token
    if "ç" in raw.casefold() and plain(raw) == token:
        token = plain(raw.casefold().replace("ç", "ss"))
    for spelled, said in (
        (r"ph", "f"),
        (r"[cs]h", "x"),
        (r"sc(?=[ei])|c(?=[ei])", "ss"),
        (r"qu(?=[ei])|[cq]", "k"),
        (r"gu(?=[ei])", "G"),
        (r"g(?=[ei])", "j"),
        (r"lh", "L"),
        (r"nh", "N"),
        (r"h", ""),
        (r"y", "i"),
        (r"w", "v"),
        (r"n(?=[pb])", "m"),
        (r"(?<=[aeiou])s(?=[aeiou])", "z"),
        (r"z(?![aeiou])", "s"),
        (r"(.)\1+", r"\1"),
        *(REDUCED if reduced else ()),
        (r"e(?=s?$)", "i"),
        (r"o(?=s?$)", "u"),
    ):
        token = re.sub(spelled, said, token)
    if reduced and len(token) >= 6:
        token = token[0] + token[1:].replace("e", "i").replace("o", "u")
    return token


def tokens(text: str) -> list[str]:
    """The line's words, its audio tags (`[excited]`) left out."""
    return [w for w in TAG.sub(" ", text).split() if plain(w)]


# UR88: both sides read the same way before they are compared, so a number written in
# digits and spoken in words, a Roman numeral or a spelled letter is one token.
UNITS = {
    "zero": 0,
    "um": 1,
    "uma": 1,
    "dois": 2,
    "duas": 2,
    "tres": 3,
    "quatro": 4,
    "cinco": 5,
    "seis": 6,
    "sete": 7,
    "oito": 8,
    "nove": 9,
    "dez": 10,
    "onze": 11,
    "doze": 12,
    "treze": 13,
    "catorze": 14,
    "quatorze": 14,
    "quinze": 15,
    "dezesseis": 16,
    "dezessete": 17,
    "dezoito": 18,
    "dezenove": 19,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
TENS = {
    "vinte": 20,
    "trinta": 30,
    "quarenta": 40,
    "cinquenta": 50,
    "sessenta": 60,
    "setenta": 70,
    "oitenta": 80,
    "noventa": 90,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
HUNDREDS = {
    "cem": 100,
    "cento": 100,
    "duzentos": 200,
    "trezentos": 300,
    "quatrocentos": 400,
    "quinhentos": 500,
    "seiscentos": 600,
    "setecentos": 700,
    "oitocentos": 800,
    "novecentos": 900,
    "hundred": 100,
}
JOINS = {"e", "and"}
CURRENCY = {"r", "real", "reais", "centavo", "centavos", "dollar", "dollars", "us"}
LETTERS = {
    "be": "b",
    "ce": "c",
    "de": "d",
    "efe": "f",
    "ge": "g",
    "aga": "h",
    "jota": "j",
    "ca": "k",
    "ele": "l",
    "eme": "m",
    "ene": "n",
    "pe": "p",
    "que": "q",
    "erre": "r",
    "esse": "s",
    "te": "t",
    "ve": "v",
    "dablio": "w",
    "xis": "x",
    "ipsilon": "y",
    "ze": "z",
}
#: Spoken Portuguese a transcriber writes out in full, or the other way round: both
#: sides read as the full form (UR145), so "pra" heard as "para" is no difference.
SHORT = {
    "pra": ("para",),
    "pras": ("para", "as"),
    "pro": ("para", "o"),
    "pros": ("para", "os"),
    "ta": ("esta",),
    "tava": ("estava",),
    "tavam": ("estavam",),
    "num": ("em", "1"),
    "numa": ("em", "1"),
}
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def roman(word: str) -> int | None:
    """An uppercase Roman numeral of two letters or more (`XIX`), else None."""
    if len(word) < 2 or not all(c in ROMAN for c in word):
        return None
    total = 0
    for a, b in zip(word, word[1:] + " ", strict=False):
        value = ROMAN[a]
        total += -value if b in ROMAN and ROMAN[b] > value else value
    return total


def open_place(number: int, value: int) -> bool:
    """Whether a number word can still join a number: its place is free (`cento e
    vinte`, `vinte e cinco`, `dois mil e vinte`), not taken (`vinte e cinco um`)."""
    if value < 10:
        return number % 10 == 0 and number % 100 != 10
    if value < 100:
        return number % 100 == 0
    return number % 1000 == 0


def canon(texts: list[str], short: bool = True) -> list[tuple[str, int]]:
    """Words as they compare, each with the index of the word it came from: numbers
    (written or spoken) as digits, currency words and a zero cents part left out,
    `por cento`/`percent` as `%`, Roman numerals as digits, spelled letters as the
    letter, and a letters-and-digits token (`F25`) as its letters and its number.
    `short` reads "pra" as "para" (`SHORT`)."""
    out: list[tuple[str, int]] = []
    number, start = None, 0
    i = 0

    def close() -> None:
        nonlocal number
        if number is not None:
            out.append((str(number), start))
            number = None

    while i < len(texts):
        raw = texts[i]
        word = plain(raw)
        value = UNITS.get(word, TENS.get(word, HUNDREDS.get(word)))
        if value is not None:
            if (
                number is not None
                and word != "hundred"
                and not open_place(number, value)
            ):
                close()  # "vinte e cinco um jogo": the "um" starts a number of its own
            if number is None:
                number, start = 0, i
            number = number * 100 if word == "hundred" else number + value
            i += 1
            continue
        if word in JOINS and i + 1 < len(texts):
            nxt = plain(texts[i + 1])
            # "vinte e cinco", and "um real e setenta": an "e" between two numbers.
            after_number = number is not None or (out and out[-1][0].isdigit())
            if after_number and (nxt in UNITS or nxt in TENS):
                i += 1
                continue
        after_number = number is not None or (out and out[-1][0].isdigit())
        if word == "virgula" and after_number and i + 1 < len(texts):
            # "quatro vírgula oito" is "4,8", its whole part and its decimals (UR155)
            nxt = plain(texts[i + 1])
            if nxt[:1].isdigit() or nxt in UNITS or nxt in TENS or nxt in HUNDREDS:
                close()
                i += 1
                continue
        if word in ("mil", "thousand") and number is not None:
            number *= 1000
            i += 1
            continue
        close()
        if (
            word in ("por", "per")
            and i + 1 < len(texts)
            and plain(texts[i + 1])
            in (
                "cento",
                "cent",
            )
        ):
            out.append(("%", i))
            i += 2
            continue
        if word == "percent" or raw.strip().endswith("%"):
            digits = re.sub(r"\D", "", raw)
            if digits:
                out.append((digits, i))
            out.append(("%", i))
            i += 1
            continue
        if word in CURRENCY or raw.strip().upper() in ("R$", "US$", "$"):
            i += 1
            continue
        numeral = roman(re.sub(r"[^\w]", "", raw))
        if numeral is not None:
            out.append((str(numeral), i))
            i += 1
            continue
        if re.fullmatch(r"[\d.,]+", word):
            whole, _, cents = re.sub(r"[.,](?=\d{3}\b)", "", word).partition(",")
            if whole := whole.replace(".", ""):  # ",92", a price split from its reais
                out.append((whole, i))
            if cents.strip("0"):
                out.append((cents, i))
            i += 1
            continue
        split = re.fullmatch(r"([a-z]+)(\d+)", word)
        if split:
            out += [(split.group(1), i), (split.group(2), i)]
            i += 1
            continue
        split = re.fullmatch(r"(\d+)(d)", word)  # "3D", said "três dê" (UR155)
        if split:
            out += [(split.group(1), i), (split.group(2), i)]
            i += 1
            continue
        if short and word in SHORT:
            out += [(full, i) for full in SHORT[word]]
            i += 1
            continue
        out.append((LETTERS.get(word, word), i))
        i += 1
    close()
    return out


def compare(
    line: str,
    words: list[dict],
    pronounce: dict | None = None,
    lexicon: dict | None = None,
    level: str = "natural",
) -> dict:
    """Align a take's transcript with its line, both read by `canon` (UR88).

    Returns `{"refused": [...], "missing": [...], "added": [...]}`: refusals are
    mapped words not heard, and a `lexicon` name heard in a form it refuses
    (`{"Dolmen": {"heard": ["Dólmen"], "refused": ["Domem"]}}`). A form under `also`
    passes too, and refuses no other (UR151). Missing and added are the other
    differences, each with its second; a word heard as another spelling of the same
    sound is none (UR149), nor is one said as Portuguese is spoken, unless `level` is
    `exact`, where the letters must match (UR153)."""
    pronounce = dict(pronounce or {})
    lexicon = lexicon or {}
    for name, forms in lexicon.items():
        if set(forms) == {"also"}:
            continue
        pronounce.setdefault(name, " ".join(forms.get("heard") or []) or name)
    said_words = tokens(line)
    written = canon(said_words, short=level != "exact")
    said = [said_words[i] for _, i in written]
    expected = [t for t, _ in written]
    spoken = canon([w["text"] for w in words], short=level != "exact")
    heard = [t for t, _ in spoken]
    # UR144: only the words this line says. The map is the whole script's, and a sound
    # of several words ("F25" as "efe vinte e cinco") made every "e" heard an "F25".
    whole = set(expected)
    accepted = {
        plain(word): {plain(word), plain(sound), *map(plain, sound.split())}
        for word, sound in pronounce.items()
        if plain(word) in whole
    }
    refusing = {
        plain(form): name
        for name, forms in lexicon.items()
        for form in forms.get("refused") or []
    }
    # A mapped word heard as its sound counts as the word itself for the alignment; a
    # word the line itself says stays that word, whatever sound it is part of (UR144).
    sound_of = {
        s: word for word, sounds in accepted.items() for s in sounds if s not in whole
    }
    for name, forms in lexicon.items():
        if plain(name) in whole:
            for form in map(plain, forms.get("also") or []):
                if form not in whole:
                    sound_of.setdefault(form, plain(name))
    # A mapped word heard as its own parts ("b2/cafelog" as "B2 CafeLog") is one word:
    # consecutive heard words that join into it are merged, keeping the first's index.
    # UR143: so is a word of the line itself, which a transcriber splits at its hyphen
    # ("bate", "-papo"), unless its parts are words of the line too.
    merged: list[tuple[str, int]] = []
    i = 0
    while i < len(heard):
        for n in (3, 2):
            joined = "".join(heard[i : i + n])
            parts = heard[i : i + n]
            if i + n <= len(heard) and (
                joined in accepted
                or joined in sound_of
                or (joined in whole and not whole.issuperset(parts))
            ):
                merged.append((joined, spoken[i][1]))
                i += n
                break
        else:
            merged.append((heard[i], spoken[i][1]))
            i += 1
    aligned = [sound_of.get(w, w) for w, _ in merged]
    found = {"refused": [], "missing": [], "added": []}

    def at(index: int) -> int:
        """The transcript index of the merged word `index` (its end, past the last)."""
        return merged[index][1] if index < len(merged) else len(words)

    def second(index: int) -> float:
        if not words:
            return 0.0
        return round(words[min(at(index), len(words) - 1)]["start"], 2)

    for n, (token, index) in enumerate(merged):
        if token in refusing:
            found["refused"].append(
                {
                    "word": refusing[token],
                    "at": second(n),
                    "heard": words[index]["text"],
                }
            )
    voiced, came = expected, aligned
    if level != "exact":
        spoken_so = level == "natural"
        voiced = [
            sound(t, raw, spoken_so) for t, raw in zip(expected, said, strict=True)
        ]
        came = [
            sound(t, words[i]["text"], spoken_so)
            for t, (_, i) in zip(aligned, merged, strict=True)
        ]
    matcher = SequenceMatcher(a=voiced, b=came, autojunk=False)
    for op, a0, a1, b0, b1 in matcher.get_opcodes():
        if op == "equal":
            continue
        # the same letters with the space elsewhere: "de graça" heard as "degraça"
        wrote = dict.fromkeys(i for _, i in written[a0:a1])
        came_as = "".join(plain(w["text"]) for w in words[at(b0) : at(b1)])
        if "".join(plain(said_words[i]) for i in wrote) == came_as:
            continue
        for i in range(a0, a1):
            row = {"word": said[i], "at": second(b0)}
            if expected[i] in accepted:
                instead = " ".join(w["text"] for w in words[at(b0) : at(b1)])
                found["refused"].append({**row, "heard": instead or "nothing"})
            else:
                found["missing"].append(row)
        for j in range(b0, b1):
            text = " ".join(w["text"] for w in words[at(j) : at(j + 1)])
            found["added"].append({"word": text, "at": second(j)})
    seen, refused = set(), []
    for row in found["refused"]:
        if (row["word"], row["at"]) not in seen:
            seen.add((row["word"], row["at"]))
            refused.append(row)
    found["refused"] = refused
    return found


def message(take: str, found: dict) -> str:
    rows = [
        f"{take}: {r['word']!r} heard as {r['heard']!r} at {r['at']:g} s"
        for r in found["refused"]
    ]
    return "; ".join(rows)
