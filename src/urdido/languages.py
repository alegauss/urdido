"""UR65: every table a declaration keys by language carries each language it declares.

A video declares its languages once (`[video] languages`), and many tables are keyed by
them: the cards' words, the narration script's lines and titles, the opening's pace and
proof, `[video] folders`, an `[anchors]` word, the thumbnail's words and title. A table
that lacks a declared language passed `urdido check` and then died in the build on a
bare `KeyError` (the Viglet Shio promo's English cards, after its scenes were filmed
and its takes bought). This names each one by its table, its file and the language, in
`check` and in every build, which runs the same check before anything is made.

A key starting with `_` is a note, never a language. Where a table is optional (a
chapter's `result`), it is checked only where it is given, and a table the build fills
from elsewhere when a language is absent (an `introTitle`, a chaptered video's chapter
titles) is not checked.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path


class LanguageMissing(ValueError):
    """A table keyed by language that holds neither the language nor its base."""


def base(language: str) -> str:
    """A language without its region: `pt-BR` is `pt`."""
    return language.split("-")[0].lower()


def in_language(
    value, language: str, field: str, table: str = "", *, required: bool = True
):
    """UR72: the one rule a value keyed by language is read by. A plain value is every
    language's. A table answers the language, else its base (`pt` for `pt-BR`), else
    refuses by name, or gives None where the table is optional and the caller has a
    default of its own."""
    if not isinstance(value, Mapping):
        return value
    if language in value:
        return value[language]
    if base(language) in value:
        return value[base(language)]
    if not required:
        return None
    where = f"{table}: " if table else ""
    keys = ", ".join(k for k in value if not str(k).startswith("_")) or "none"
    raise LanguageMissing(f"{where}{field} has no {language} entry ({keys})")


def declared(decl: Mapping) -> list[str]:
    languages = (decl.get("video") or {}).get("languages")
    return list(languages) if isinstance(languages, Mapping) else []


def lacking(table, languages: Iterable[str]) -> list[str]:
    """The declared languages a table keyed by language does not answer, by the rule
    `in_language` reads it with."""
    if not isinstance(table, Mapping):
        return []
    return [
        language
        for language in languages
        if language not in table and base(language) not in table
    ]


def _said(where: str, what: str, missing: list[str]) -> list[str]:
    return [f"{where}: {what} has no {language}" for language in missing]


#: The kinds whose chapter titles fall back to the recording's own name (`captions.
#: chapter_title`), so a title the script lacks is not missing.
TITLED_BY_RECORDING = ("chaptered",)


def script(
    document: Mapping, file: str, languages: list[str], kind: str | None = None
) -> list[str]:
    """The narration script's lines, titles and opening, in each declared language. An
    `introTitle` falls back to the table's default word, and a chaptered video's chapter
    title to the recording's, so neither is required."""
    found = []
    for key in ("intro", "outro"):
        if key in document:
            found += _said(file, key, lacking(document.get(key), languages))
    for name, table in (document.get("lines") or {}).items():  # UR121
        found += _said(file, f"line {name}", lacking(table, languages))
    keys = (
        ("card", "result")
        if kind in TITLED_BY_RECORDING
        else ("title", "card", "result")
    )
    for n, chapter in (document.get("chapters") or {}).items():
        for key in keys:
            table = (chapter or {}).get(key)
            found += _said(file, f"chapter {n} {key}", lacking(table, languages))
    opening = document.get("opening") or {}
    for key in ("words_per_minute", "proof"):
        found += _said(file, f"opening {key}", lacking(opening.get(key), languages))
    return found


#: The kinds that draw their cards from the cards' words (UR86).
WORDED = ("scenes", "chaptered")


def cards(
    document: Mapping,
    file: str,
    words_set,
    languages: list[str],
    kind: str | None = None,
) -> list[str]:
    """The cards' words in each declared language: `words[<set>][<language>]` where
    `[cards] words` names a set, else `words[<language>]`."""
    if "words" not in document:
        # UR86: a scenes or chaptered video draws its cards from the words; an
        # illustrated one may declare a theme alone.
        if kind in WORDED:
            return [
                f"{file}: cards have no words table; a {kind} video draws its "
                "cards from them"
            ]
        return []
    words = document["words"] or {}
    if isinstance(words_set, str):
        if words_set not in words:
            return [f"{file}: cards words have no set {words_set}"]
        words = words[words_set]
    return [
        f"{file}: cards words have no {language}"
        for language in lacking(words, languages)
    ]


#: UR72: a chaptered source's recording keys, each one value or a table by language, so
#: each language's recording keeps a folder (and the command that makes it) of its own.
RECORDING_KEYS = {
    "folder": str,
    "vertical_folder": str,
    "record_command": str,
    "vertical_record_command": str,
    "newer_than": list,
}


def recording_keys(decl: Mapping, file: str = "video.toml") -> list[str]:
    """Each recording key's shape: its type, or a table of that type answering every
    declared language."""
    source = decl.get("source") or {}
    languages = declared(decl)
    found = []
    for key, kind in RECORDING_KEYS.items():
        value = source.get(key)
        if value is None:
            continue
        shape = "a text" if kind is str else "a list"
        values = value.values() if isinstance(value, Mapping) else [value]
        if not all(isinstance(v, kind) for v in values):
            found.append(
                f"{file} [source]: {key} is {shape}, or a table of them by language"
            )
            continue
        found += _said(f"{file} [source]", key, lacking(value, languages))
    return found


def recordings(decl: Mapping, resolve) -> list[str]:
    """UR72: a recording folder declared for a language holds that language's
    recording: its `chapters.json` says so, or the build would refuse it after the
    wait. A folder shared by every language is not compared, since it holds whichever
    was recorded last."""
    import json

    source = decl.get("source") or {}
    found = []
    for key in ("folder", "vertical_folder"):
        table = source.get(key)
        if not isinstance(table, Mapping):
            continue
        for language in declared(decl):
            folder = in_language(table, language, key, required=False)
            if not isinstance(folder, str):
                continue
            try:
                chapters = Path(resolve(folder)) / "chapters.json"
                recorded = json.loads(chapters.read_text(encoding="utf-8")).get(
                    "language"
                )
            except (OSError, ValueError, AttributeError):
                continue  # not recorded yet, or a root only the build resolves
            if recorded and recorded != language:
                found.append(
                    f"{chapters}: the {language} recording folder holds a {recorded} "
                    f"recording; record {language} into it again"
                )
    return found


def declaration(decl: Mapping, file: str = "video.toml") -> list[str]:
    """The declaration's own tables keyed by language."""
    languages = declared(decl)
    found = recording_keys(decl, file)
    found += _said(
        f"{file} [video]",
        "folders",
        lacking((decl.get("video") or {}).get("folders"), languages),
    )
    thumbnail = decl.get("thumbnail") or {}
    for key in ("words", "title"):
        found += _said(
            f"{file} [thumbnail]", key, lacking(thumbnail.get(key), languages)
        )
    for scene, pins in (decl.get("anchors") or {}).items():
        for pin in pins if isinstance(pins, list) else []:
            word = (pin or {}).get("word")
            if isinstance(word, Mapping) and "text" not in word:
                found += _said(
                    f"{file} [anchors] {scene}",
                    f"the word of mark {pin.get('mark')}",
                    lacking(word, languages),
                )
    return found


def side(decl: Mapping, shape: str, document: Mapping, file: str) -> list[str]:
    """A side file's tables keyed by language, by the kind of file it is."""
    languages = declared(decl)
    if not languages or not isinstance(document, Mapping):
        return []
    if shape == "script":
        kind = (decl.get("source") or {}).get("kind")
        return script(document, file, languages, kind)
    if shape == "cards":
        words_set = (decl.get("cards") or {}).get("words")
        kind = (decl.get("source") or {}).get("kind")
        return cards(document, file, words_set, languages, kind)
    return []
