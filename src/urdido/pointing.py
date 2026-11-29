"""UR92: a sentence that points at the picture has its footage pinned to a word.

A line with "olha", "veja" or "look" promises that what it points at is on screen as it
is said. An explainer pins footage to a word with a shot's `moment` and `word` (UR84);
`urdido check` and every build refuse a script sentence holding a pointing word when no
shot under its line pins a moment to a word of that sentence.

The pointing words are a per-language default below, matched by the language's base
(`pt` for `pt-BR`); the script's `pointing` (`{"pt": ["olha", "repara"]}`) replaces
the list for a language, and an empty list turns the check off for it. A word is
matched whole and with its accents, so "ó" is not "o", and only where it opens a
clause, so "change the look" points at nothing.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Mapping
from pathlib import Path

#: The words that point at the picture, by base language. "see" is left out of English:
#: an explainer says "as we will see" far more often than it points with it.
DEFAULTS = {
    "pt": ["olha", "olhe", "veja", "repara", "repare", "se liga", "ó", "saca só"],
    "en": ["look", "check out", "notice", "watch this"],
    "es": ["mira", "fíjate", "observa"],
}


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold())


def bare(word: str) -> str:
    """A word without accents, to compare a shot's word with the sentence's."""
    return "".join(
        c for c in unicodedata.normalize("NFKD", word) if not unicodedata.combining(c)
    )


def words_for(script: Mapping, language: str) -> list[str]:
    from urdido.languages import in_language

    own = in_language(
        script.get("pointing") or {}, language, "pointing", required=False
    )
    if own is not None:
        return list(own)
    return DEFAULTS.get(language.split("-")[0].lower(), [])


def pointer(sentence: str, words: list[str]) -> str | None:
    """The first pointing word a sentence holds where it opens a clause (among a
    clause's first two words: "Cara, olha", "Now look"), or None. "Change the look"
    names a look; it points at nothing."""
    for clause in re.split(r"[,;:—–]| - ", sentence):
        said = tokens(clause)
        for word in words:
            want = tokens(word)
            if want and any(said[i : i + len(want)] == want for i in range(2)):
                return word
    return None


def pinned(sentence: str, shots: list[Mapping]) -> bool:
    """Whether a shot pins a footage moment to a word of the sentence."""
    said = [bare(t) for t in tokens(sentence)]
    for shot in shots:
        if "moment" not in shot:
            continue
        word = shot.get("word")
        text = word.get("text") if isinstance(word, Mapping) else word
        want = [bare(t) for t in tokens(text or "")]
        if want and any(
            said[i : i + len(want)] == want for i in range(len(said) - len(want) + 1)
        ):
            return True
    return False


def unpinned(script: Mapping, shots_doc: Mapping, language: str) -> list[dict]:
    """Each pointing sentence of a language with no footage pinned to it."""
    from urdido.captions import sentences
    from urdido.pipelines.explainer import lines

    words = words_for(script, language)
    if not words:
        return []
    by_take = {
        s.get("take"): s.get("shots") or [] for s in shots_doc.get("segments") or []
    }
    out = []
    for take, text, _ in lines(script, language):
        for sentence in sentences(text):
            word = pointer(sentence, words)
            if word and not pinned(sentence, by_take.get(take, [])):
                out.append({"take": take, "sentence": sentence, "word": word})
    return out


def problems(decl: Mapping, resolve) -> list[str]:
    """`check`'s refusals: each pointing sentence of an explainer left unpinned."""
    from urdido.languages import declared

    source = decl.get("source") or {}
    script_file = (decl.get("narration") or {}).get("script")
    if source.get("kind") != "explainer" or not isinstance(script_file, str):
        return []
    try:
        script = json.loads(Path(resolve(script_file)).read_text("utf-8-sig"))
        shots_doc = json.loads(Path(resolve(source["shots"])).read_text("utf-8-sig"))
    except (OSError, ValueError, KeyError, TypeError):
        return []  # a missing or broken file is reported where it is read
    found = []
    for language in declared(decl):
        try:
            rows = unpinned(script, shots_doc, language)
        except (KeyError, TypeError, ValueError):
            continue  # a line missing in a language is named by the language check
        found += [
            f"{source['shots']}: {row['take']} says {row['word']!r} in "
            f'"{row["sentence"]}" ({language}) and no shot pins a footage moment to '
            "a word of it; give a shot under it a `moment` and a `word`, or set the "
            "script's `pointing`"
            for row in rows
        ]
    return found
