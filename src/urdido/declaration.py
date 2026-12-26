"""The keys a video.toml may hold, checked before anything is built (UR23).

    urdido check <video.toml>      refuse unknown and missing keys, building nothing
    urdido check --schema          print the JSON Schema editors and the docs read

Every table the code reads is named here with its keys. A key the schema does not know
is refused with its file, its table and the nearest valid name, so a typo costs a
second, not a partial build. A table marked as a map takes any key (a language, an
instance's name, a root) and holds values of one shape.
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from difflib import get_close_matches
from pathlib import Path

ANY = None  # a value the schema does not shape

#: Values of one type (UR47): a number (an int or a float, never a bool), a text,
#: a true or false, a list.
NUMBER = {"type": "number"}
TEXT = {"type": "string"}
FLAG = {"type": "boolean"}
LIST = {"type": "array"}


def typed_ok(value, kind: str) -> bool:
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, {"string": str, "boolean": bool, "array": list}[kind])


def table(keys: dict, required: tuple[str, ...] = ()) -> dict:
    return {"keys": keys, "required": required}


def mapping(value) -> dict:
    """A table whose keys are names (a language, an instance), values of one shape."""
    return {"map": value}


def array(item) -> dict:
    return {"array": item}


LANGUAGES = mapping(ANY)
#: A drawn presenter's keys (UR78), the `[presenter]` table's and each speaker's.
PRESENTER_KEYS = {
    "sprites": TEXT,
    "pose": TEXT,
    "poses": mapping(TEXT),
    "corner": TEXT,
    "height": NUMBER,
    "margin": LIST,
    "open": NUMBER,
    "half": NUMBER,
}
PICTURE = table(
    {
        "file": ANY,
        "at": ANY,
        "box": ANY,
        "reason": ANY,
        "license": ANY,
        "author": ANY,
        "url": ANY,
        "fit": ANY,
        "margin": ANY,
        "background": ANY,
    },
    required=("file",),
)

#: Every table of a video.toml, and what it holds.
SCHEMA = table(
    {
        "video": table(
            {
                "name": ANY,
                "languages": LANGUAGES,
                "folders": LANGUAGES,
                "title_languages": ANY,
                "revision": ANY,
                "base": ANY,
                "published": ANY,
                "frame": ANY,
                # UR125: a video with no narration, said so rather than faked.
                "silent": FLAG,
                # UR127: the longest the full cut may run, checked by every plan.
                "max_seconds": NUMBER,
            },
            required=("name", "languages"),
        ),
        "roots": mapping(ANY),
        "output": table({"folder": ANY, "parts": ANY}),
        "source": table(
            {
                "kind": ANY,
                "declaration": ANY,
                "listing": ANY,
                "folder": ANY,
                "vertical_folder": ANY,
                "recording": ANY,
                "chapters": ANY,
                "newer_than": ANY,
                "record_command": ANY,
                "vertical_record_command": ANY,
                "shots": ANY,
                "footage": ANY,
                "lead": ANY,
                "gap": ANY,
                "end": ANY,
                "styles": ANY,
                "closing": LANGUAGES,
                "fonts": ANY,
                "sources": ANY,
                # UR77: an explainer's media library (`urdido library`), whose approved
                # candidates a shot names as `library:<candidate>` with its `range`.
                "library": TEXT,
                # UR98: a rendered source's picture, its frame rate and its timeline.
                "picture": ANY,
                "fps": NUMBER,
                "timeline": ANY,
            },
            required=("kind",),
        ),
        "narration": table(
            # UR87: `breath`, the least pause between two takes, in seconds. UR75:
            # `commercial`, true where the channel earns, so a take on a
            # non-commercial voice is refused.
            {
                "script": ANY,
                "takes": ANY,
                "tempo": ANY,
                "breath": NUMBER,
                "commercial": {"type": "boolean"},
            },
            required=("script", "takes"),
        ),
        "cards": table(
            {
                "declaration": ANY,
                "words": ANY,
                "channel": ANY,
                # UR127: seconds a card holds with no voice, a chapter's title card
                # before its footage, and the closing card.
                "seconds": NUMBER,
                "title": NUMBER,
                "closing": NUMBER,
            }
        ),
        "music": table(
            {
                "bed": ANY,
                "reference": ANY,
                "between": ANY,
                "under": ANY,
                "ramp": ANY,
                "footage": ANY,
            }
        ),
        "audio": table({"target": ANY, "peak": ANY, "tolerance": ANY, "margin": ANY}),
        "opening": table(
            {
                "intro": ANY,
                "intro_meta": ANY,
                "footage": ANY,
                "photos": ANY,
                "store": ANY,
                "screens": array(table({"path": ANY, "scroll": ANY, "follow": ANY})),
                "cold_open": array(table({"chapter": ANY, "seconds": ANY})),
            }
        ),
        "cuts": table({"teaser": ANY}),
        "captions": table(
            {
                "translations": mapping(
                    table({"file": ANY, "track": ANY}, required=("file",))
                ),
                "burn": ANY,
                "safe_area": table({"bottom": ANY, "action": ANY}),
            }
        ),
        "highlights": table(
            {"declaration": ANY, "fonts": ANY}, required=("declaration",)
        ),
        "claims": table({"declaration": ANY, "action": ANY}),
        "description": table(
            {
                "summary": ANY,
                "notes": ANY,
                "sources": ANY,
                "generated": ANY,
                "strings": ANY,
                "license_label": ANY,
                "license_url": ANY,
                "changes": ANY,
            }
        ),
        "endscreen": table(
            {
                "next": TEXT,
                "title": ANY,
                "seconds": ANY,
                "subscribe": ANY,
                # UR85: the report urdido retention --out kept, one or by language.
                "retention": ANY,
                "cards": array(
                    table(
                        # A second, or "drop:<n>": before the report's n-th drop.
                        {"at": ANY, "url": TEXT, "title": ANY},
                        required=("at", "url"),
                    )
                ),
            },
            required=("next",),
        ),
        "text_checks": table({"action": ANY, "protected_tokens": ANY, "glyphs": ANY}),
        "mark": table(
            {
                "logo": ANY,
                "corner": ANY,
                "margin": ANY,
                "size": ANY,
                "opacity": ANY,
                "font": ANY,
                "background": ANY,
                "text": ANY,
            }
        ),
        "upload": table(
            {
                "privacy": TEXT,
                "playlist": TEXT,
                "title": ANY,
                "credentials": TEXT,
                "quota": NUMBER,
            }
        ),
        "presenter": table(
            {
                **PRESENTER_KEYS,
                # UR78: a presenter for each speaker the script's read_by names.
                "by_speaker": mapping(table(PRESENTER_KEYS, required=("sprites",))),
            }
        ),
        "anchors": mapping(ANY),
        "qa": table({"flashes": ANY, "flash_threshold": ANY, "flash_refuse": ANY}),
        "publish": table({"declaration": ANY}, required=("declaration",)),
        "resolve": table({"declaration": ANY}, required=("declaration",)),
        "thumbnail": table(
            {
                "layout": ANY,
                "out": ANY,
                "picture": PICTURE,
                "proof": PICTURE,
                "words": LANGUAGES,
                "title": LANGUAGES,
                "check": table({"stopwords": ANY, "superlatives": ANY, "drawn": ANY}),
            }
        ),
        # Two cutters read [shorts], one per table (UR48): a scenes build's selection
        # (`declaration` alone, SELECTION_KEYS) or `urdido shorts` (the rest).
        # UR76: each key with its value's shape, so the reference says what it holds.
        # `plan`, `picture`, `mix`, `words` and `out` are paths from the declaration's
        # folder; `words` and `out` take `{language}`, `{take}` and `{n}`. An outside
        # video names `video` and `transcript` instead, and each cut `start`, `length`.
        "shorts": table(
            {
                "declaration": TEXT,
                "plan": TEXT,
                "picture": TEXT,
                "mix": TEXT,
                "words": TEXT,
                "video": TEXT,
                "transcript": TEXT,
                "out": TEXT,
                "link": TEXT,
                "tags": LIST,
                "sources": TEXT,
                "credit": TEXT,
                "fixes": mapping(TEXT),
                "notes": LANGUAGES,
                "look": table(
                    {
                        "night": TEXT,
                        "accent": TEXT,
                        "ink": TEXT,
                        "title_font": TEXT,
                        "text_font": TEXT,
                        "fonts": TEXT,
                    }
                ),
                "rules": table(
                    {
                        "speed": NUMBER,
                        "tail": NUMBER,
                        "pointer": NUMBER,
                        "punch_after": NUMBER,
                        "punch": NUMBER,
                        "top": NUMBER,
                        "caption_chars": NUMBER,
                        "loudness": NUMBER,
                        "true_peak": NUMBER,
                        "title_chars": NUMBER,
                        "hashtags": LIST,
                        "seconds": LIST,
                        "hard_seconds": NUMBER,
                        "fit": TEXT,
                        "fill_blur": NUMBER,
                        "fill_dim": NUMBER,
                    }
                ),
                "pointer": mapping(table({"lead": TEXT, "key": TEXT})),
                "cut": array(
                    table(
                        {
                            "n": NUMBER,
                            "takes": LIST,
                            "start": NUMBER,
                            "length": NUMBER,
                            "hook": LIST,
                            "title": TEXT,
                            "text": TEXT,
                            "pointer": ANY,
                            # UR115: the cut's own name, {name} in [shorts] out.
                            "name": TEXT,
                        },
                        required=("n", "hook", "title", "text"),
                    )
                ),
            }
        ),
        "record": table(
            {
                "step": array(
                    table(
                        {"name": ANY, "command": ANY, "makes": ANY, "always": ANY},
                        required=("name", "command"),
                    )
                )
            }
        ),
        "terminal": table(
            {
                "work": TEXT,
                "session": TEXT,
                "shell": TEXT,
                "title": TEXT,
                "keep": mapping(TEXT),
                "scenes": mapping(table({"commands": LIST}, required=("commands",))),
            }
        ),
        "page": table(
            {
                "viewport": LIST,
                "scenes": mapping(
                    table(
                        {
                            "url": TEXT,
                            "find": LIST,
                            "hold": NUMBER,
                            "within": TEXT,
                            "color": TEXT,
                        },
                        required=("url", "find"),
                    )
                ),
            }
        ),
        "instances": mapping(
            table(
                {
                    "run": ANY,
                    "setup": ANY,
                    "compose": ANY,
                    "timeout": ANY,
                    "ready": ANY,
                    "url": ANY,
                    "ready_status": ANY,
                    "startup_logs_service": ANY,
                },
                required=("url",),
            )
        ),
    },
    required=("video",),
)

#: The keys whose values have one type, by table (UR47).
TYPES = {
    "video": {
        "name": TEXT,
        "revision": TEXT,
        "frame": LIST,
        "base": TEXT,
        "published": TEXT,
    },
    "output": {"folder": TEXT, "parts": TEXT},
    "source": {
        "kind": TEXT,
        "declaration": TEXT,
        "listing": TEXT,
        # `folder`, `vertical_folder`, the record commands and `newer_than` are one
        # value or a table of them by language (UR72): `languages.recording_keys`.
        "recording": TEXT,
        "chapters": NUMBER,
        "shots": TEXT,
        "footage": TEXT,
        "lead": NUMBER,
        "gap": NUMBER,
        "end": NUMBER,
        "styles": TEXT,
        "fonts": TEXT,
        "sources": TEXT,
    },
    "narration": {"script": TEXT, "takes": TEXT, "tempo": NUMBER},
    "cards": {"declaration": TEXT, "channel": TEXT},
    "music": {
        "bed": TEXT,
        "reference": NUMBER,
        "between": NUMBER,
        "under": NUMBER,
        "ramp": NUMBER,
        # UR131: the bed's level under footage that plays its own sound (0: gone);
        # absent, the bed ducks only under the takes.
        "footage": NUMBER,
    },
    "audio": {"target": NUMBER, "peak": NUMBER, "tolerance": NUMBER, "margin": NUMBER},
    "cuts": {"teaser": FLAG},
    "highlights": {"declaration": TEXT, "fonts": TEXT},
    "claims": {"declaration": TEXT, "action": TEXT},
    "endscreen": {"seconds": NUMBER, "subscribe": FLAG},
    "text_checks": {"action": TEXT, "glyphs": FLAG},
    "mark": {
        "logo": TEXT,
        "corner": TEXT,
        "size": NUMBER,
        "opacity": NUMBER,
        "font": TEXT,
        "background": TEXT,
        "text": TEXT,
        "margin": LIST,
    },
    "qa": {"flashes": TEXT, "flash_threshold": NUMBER, "flash_refuse": NUMBER},
    "thumbnail": {"layout": TEXT, "out": TEXT},
}
for _table, _keys in TYPES.items():
    for _key, _kind in _keys.items():
        assert _key in SCHEMA["keys"][_table]["keys"], (_table, _key)
        SCHEMA["keys"][_table]["keys"][_key] = _kind

#: What an absent key means, by table (UR47): `setting` reads it, and the reference
#: prints it, so no module holds a default of its own.
DEFAULTS = {
    "video": {"frame": [1920, 1080]},
    "output": {"folder": "video", "parts": "parts"},
    "source": {"footage": "footage", "lead": 0.4, "gap": 0.5, "end": 4.5},
    "narration": {"tempo": 1.0},
    "music": {"reference": -18.0, "between": 0.4, "under": 0.2, "ramp": 0.4},
    "audio": {"target": -14.0, "peak": -1.0, "tolerance": 0.3, "margin": 1.5},
    "cuts": {"teaser": False},
    "claims": {"action": "warn"},
    "endscreen": {"seconds": 20.0, "subscribe": True},
    "mark": {"corner": "top-left", "margin": [70, 50], "size": 44, "opacity": 0.9},
    "qa": {"flashes": "error", "flash_threshold": 6.0, "flash_refuse": 40.0},
}
for _table, _keys in DEFAULTS.items():
    for _key, _value in _keys.items():
        _shape = SCHEMA["keys"][_table]["keys"][_key]
        assert typed_ok(_value, _shape["type"]), (_table, _key)
        SCHEMA["keys"][_table]["keys"][_key] = {**_shape, "default": _value}


#: Defaults that differ by source kind (UR59), over DEFAULTS: an explainer's bed sits
#: lower under the voice, as the Japode videos were mixed. UR129 moved the explainer
#: onto the shared mixer, which brings the bed to `reference` first; these gains put a
#: bed mastered at -14 LUFS where the old mixer did, within 0.2 dB between the lines
#: and under them.
KIND_DEFAULTS = {"explainer": {"music": {"between": 0.14, "under": 0.09}}}
for _kind, _tables in KIND_DEFAULTS.items():
    for _table, _keys in _tables.items():
        for _key, _value in _keys.items():
            _shape = SCHEMA["keys"][_table]["keys"][_key]
            assert "default" in _shape and typed_ok(_value, _shape["type"])
            _shape.setdefault("by_kind", {})[_kind] = _value


def setting(decl: dict, table: str, key: str):
    """A video.toml value, or the default the schema holds for it (None if none),
    the source kind's own where it has one."""
    if (decl.get(table) or {}).get(key) is None:
        kind = (decl.get("source") or {}).get("kind")
        own = KIND_DEFAULTS.get(kind, {}).get(table, {})
        if key in own:
            return own[key]
    return held(decl.get(table) or {}, SCHEMA["keys"][table], key)


def held(values: dict, shape: dict, key: str):
    """A table's value, or the default its shape holds for the key (None if none);
    a key the shape lacks is a bug, and raises."""
    value = values.get(key)
    if value is not None:
        return value
    default = (shape["keys"][key] or {}).get("default")
    return list(default) if isinstance(default, list) else default


#: The narration script a declaration names (`[narration] script`), UR47.
SCRIPT = table(
    {
        "voice": ANY,
        "voiceName": ANY,
        "narrator": ANY,
        "model": ANY,
        "intro": LANGUAGES,
        "outro": LANGUAGES,
        # UR121: lines named by the script, read in their order after the others.
        "lines": mapping(LANGUAGES),
        "introTitle": LANGUAGES,
        "chapters": mapping(
            table({"title": LANGUAGES, "card": LANGUAGES, "result": LANGUAGES})
        ),
        "pronounce": ANY,
        "alignment_aliases": ANY,
        "opening": table({"words_per_minute": ANY, "proof": ANY}),
        "stability": ANY,
        "similarity": ANY,
        "style": ANY,
        "speed": ANY,
        # UR113: a fixed seed, directions sent as instructions, a question's one.
        "seed": NUMBER,
        "direct": TEXT,
        "question": TEXT,
        # UR141: a recording of the person the voice was cloned from.
        "reference": TEXT,
        # UR80: the voices that read the script, and which line each one reads.
        "speakers": mapping(
            table(
                {
                    "voice": TEXT,
                    "model": TEXT,
                    "stability": NUMBER,
                    "similarity": NUMBER,
                    "style": NUMBER,
                    "speed": NUMBER,
                    "name": TEXT,
                    # UR113: how a VoiceStudio voice is directed.
                    "seed": NUMBER,
                    "direct": TEXT,
                    "question": TEXT,
                    # UR141: the person's own recording, its words in a .txt beside.
                    "reference": TEXT,
                },
                required=("voice",),
            )
        ),
        "read_by": mapping(TEXT),
        # UR83: a line's own delivery, and the direction its voice is given.
        "delivery": mapping(
            table(
                {
                    "stability": NUMBER,
                    "similarity": NUMBER,
                    "style": NUMBER,
                    "speed": NUMBER,
                }
            )
        ),
        "directions": mapping(TEXT),
        # UR120: per line, per language, the text the voice reads instead of the
        # written one, which the hearing and the captions keep.
        "say": mapping(mapping(TEXT)),
        # UR124: per line, per language, a take file urdido did not buy (a path from
        # the takes folder), placed like a bought take and never bought.
        "given": mapping(mapping(TEXT)),
        "by_sentence": LIST,
        "breath": NUMBER,
        # UR90: up to this many takes of a line, the best scored kept.
        "best_of": NUMBER,
        # UR88: per name, the heard forms that pass and those that refuse a take.
        # UR151: `also`, heard forms that pass without refusing any other.
        "lexicon": mapping(table({"heard": LIST, "refused": LIST, "also": LIST})),
        # UR153: `natural` (Portuguese as spoken) or `exact` (letter by letter).
        "exactness": TEXT,
        # UR150: a second local transcriber, asked only of a take the first faults.
        "second_hearing": TEXT,
        # UR89: the least pitch range (semitones) and the most syllables a second;
        # UR95: the least seconds a syllable of a last word, and the highest close;
        # UR141: the longest pause, and the longest where the text writes no mark.
        "prosody": table(
            {
                "min_range": NUMBER,
                "max_rate": NUMBER,
                "min_pace": NUMBER,
                "max_fall": NUMBER,
                "max_pause": NUMBER,
                "max_inner": NUMBER,
            }
        ),
        # UR92: per language, the words that point at the picture.
        "pointing": mapping(LIST),
    },
)

#: UR121: the kinds whose build reads the script's intro, chapters and outro by name;
#: a rendered source or a declaration with no [source] reads any line the script names.
NAMED_LINES = ("chaptered", "scenes", "illustrated", "explainer")


def script_lines(decl: dict, document: dict, file: str) -> list[str]:
    """The script's lines as the declaration's kind reads them (UR121)."""
    from urdido.narration import LINE_NAME

    kind = (decl.get("source") or {}).get("kind")
    missing = [k for k in ("intro", "chapters", "outro") if k not in document]
    own = document.get("lines") or {}
    if kind in NAMED_LINES and missing:
        return [f"{file}: {a_kind(kind)} needs the script's {', '.join(missing)}"]
    if len(missing) == 3 and not own:
        return [
            f"{file}: the script has no line; "
            "give it lines, or intro, chapters and outro"
        ]
    found = []
    named = {k for k in ("intro", "outro") if k in document} | {
        f"chapter-{n}{end}"
        for n in (document.get("chapters") or {})
        for end in ("", "-result")
    }
    for name in own:
        if not LINE_NAME.fullmatch(name):
            found.append(
                f"{file} [lines.{name}]: a line's name is letters, digits, - and _, "
                "as its take file is named"
            )
        elif name in named:
            found.append(f"{file} [lines.{name}]: the script already reads {name}")
    return found


_MEDIA = table(
    {
        k: ANY
        for k in (
            "file",
            "title",
            "author",
            "url",
            "license",
            "license_url",
            "license_label",
            "plain_background",
            "brand_mark",
            "fit",
            "people",
            "events",
            "categories",
            "topics",
            "section",
            "sha256",
            "retrieved",
            "download_url",
            "rejected",
            "library",
            "candidate",
            "range",
            "kind",
            "screen_recording",
            "source_id",
            "source_offset",
            "changes",
            "copyright",
            "notice",
            "disclaimer",
            "attribution",
            "attribution_required",
            "credit_label",
        )
    }
)
_BEAT = table(
    {
        k: ANY
        for k in (
            "id",
            "title",
            "caption",
            "text",
            "kicker",
            "source",
            "layout",
            "asset",
            "at",
            "weight",
            "seconds",
            "static",
            "from_word",
            "sound",
            "overlay_seconds",
            "brand_mark",
            "presentation",
            "big",
            "quote",
            "by",
            "items",
            "crop",
            "fit",
            "hero",
            "people",
            "events",
            "topics",
            "categories",
            "screen_recording",
            "mark_only",
        )
    }
)
#: What an absent beat key means (UR47): a date card, shown full frame, from the clip's
#: start, weighed like any other beat, moving unless said static.
BEAT_DEFAULTS = {
    "layout": {**TEXT, "default": "date"},
    "presentation": {**TEXT, "default": "full"},
    "at": {**NUMBER, "default": 0},
    "weight": {**NUMBER, "default": 1},
    "static": {**FLAG, "default": False},
}
_BEAT["keys"].update(BEAT_DEFAULTS)
BEAT = _BEAT
#: The storyboard an illustrated source names (`[source] declaration`), UR47.
STORYBOARD = table(
    {
        "title": ANY,
        "description": ANY,
        "credits": ANY,
        "generated": ANY,
        "logo": ANY,
        "brand": ANY,
        "series": ANY,
        "brand_mark": ANY,
        "max_asset_uses": ANY,
        "asset_use_limits": ANY,
        "max_static_seconds": ANY,
        "entities": ANY,
        "pauses": ANY,
        "repetition": ANY,
        "sources": mapping(table({"label": ANY, "url": ANY, "credit_label": ANY})),
        "media": mapping(_MEDIA),
        "scenes": mapping(array(_BEAT)),
    },
    required=("scenes",),
)


#: The cards declaration (`[cards] declaration`): the theme and the words, UR47.
#: UR128: the colours a cards theme declares, and what each one paints.
CARD_COLORS = {
    "text": "a card's words, a badge and a link's address",
    "muted": "a card's kicker and line, and a link's label",
    "accent": "an emphasised word in a title and a chapter card's pill",
    "ink": "the words on the pill and on a badge",
    "hot": "the main link's tile and a hot badge",
    "hotText": "the words on a hot badge",
    "mainLabel": "the main link's label",
    "tile": "a link's tile",
    "tileBorder": "a link tile's border",
}

#: UR128: the words a language's table in the cards holds, and the card that prints it.
CARD_WORDS = {
    "brand": "the opening card's title (unless openTitle) and a clip's first card",
    "what": "the opening card's kicker (unless openKicker) and a clip's first card",
    "line": "the opening card's line",
    "openKicker": "the opening card's kicker, optional",
    "openTitle": "the opening card's title, optional",
    "badges": "badges under the opening card's line, each `[text, hot]`, optional",
    "chapter": "the word before a chapter card's number",
    "store": "the line under a chapter card's title",
    "tryIt": "the closing card's kicker",
    "tryTitle": "the closing card's title",
    "tryLinks": "the closing card's links: `{icon, label, url}`, the icon one of "
    "store, docs, code",
    "fullIt": "a chapter clip's last card's kicker",
    "fullTitle": "a chapter clip's last card's title",
}

CARDS = table(
    {
        "theme": table(
            {
                "name": ANY,
                "source": ANY,
                "palette": ANY,
                "background": ANY,
                # UR128: the nine colours the cards paint, each a CSS colour.
                "colors": table({name: TEXT for name in CARD_COLORS}),
                "fonts": table(
                    {
                        "dir": TEXT,
                        "display": table(
                            {"family": TEXT, "files": mapping(TEXT)},
                            required=("files",),
                        ),
                        "text": table(
                            {"family": TEXT, "file": TEXT},
                            required=("file",),
                        ),
                    },
                    required=("dir", "display", "text"),
                ),
                "glow": table({"color": TEXT, "landscape": TEXT, "portrait": TEXT}),
                "ridges": table(
                    {
                        "far": table({"fill": TEXT, "points": TEXT}),
                        "near": table({"fill": TEXT, "points": TEXT}),
                        "height": table({"landscape": NUMBER, "portrait": NUMBER}),
                        "drift": table({"far": NUMBER, "near": NUMBER}),
                    }
                ),
            }
        ),
        # By language, or by set and then language where `[cards] words` names a set;
        # CARD_WORDS lists what a language's table holds.
        "words": mapping(ANY),
    },
    required=("theme",),
)
#: The highlights declaration (`[highlights] declaration`), UR47.
HIGHLIGHTS = table(
    {
        # `margin`: px from the bottom edge at 1080p, lifting the highlights clear of a
        # player's captions (VM48); 85 keeps the earlier videos unchanged.
        "style": table(
            {"font": ANY, "color": ANY, "margin": {**NUMBER, "default": 85}}
        ),
        "lines": mapping(
            array(
                table(
                    {
                        "show": ANY,
                        "hear": ANY,
                        "duration": {**NUMBER, "default": 2.8},
                        "look": ANY,
                    },
                    required=("show",),
                )
            )
        ),
    }
)
#: An explainer's shots (`[source] shots`), UR47: per take, the shots under its line
#: (a shot with no `dur` shares what the fixed ones leave), and the keywords that pop
#: in when the take says them.
SHOT = table(
    {
        "src": TEXT,
        # A second, "auto" (past the clip's black lead-in and still cards, UR77), or
        # {"find": "what it shows"} (the shot a local vision model says shows it, UR93).
        "at": ANY,
        # UR84: a second of the source (`moment`) that lands on a narration `word`, or
        # {"find": "what it shows"}, the start of the shot that shows it (UR93).
        "moment": ANY,
        "word": ANY,
        "dur": NUMBER,
        "speed": {**NUMBER, "default": 1.0},
        "box": LIST,
        # UR77: the accepted range of a `library:<candidate>` shot, by its id.
        "range": TEXT,
    },
    required=("src",),
)
SHOTS = table(
    {
        "title": ANY,
        "about": ANY,
        "callouts_about": ANY,
        "segments": array(
            table({"take": TEXT, "shots": array(SHOT)}, required=("take", "shots"))
        ),
        "callouts": mapping(
            array(table({"show": TEXT, "hear": TEXT, "def": TEXT}, required=("show",)))
        ),
    },
    required=("title", "segments"),
)
#: One highlight line, whose `duration` defaults in the schema (UR47).
HIGHLIGHT_LINE = HIGHLIGHTS["keys"]["lines"]["map"]["array"]
#: The claims declaration (`[claims] declaration`), UR47.
CLAIMS = table(
    {
        "version": ANY,
        "claims": array(
            table(
                {
                    k: ANY
                    for k in (
                        "id",
                        "take",
                        "language",
                        "text",
                        "anchor",
                        "kind",
                        "value",
                        "card",
                        "evidence",
                        "illustrations",
                        "review",
                        "reviews",
                    )
                }
            )
        ),
    },
    required=("version", "claims"),
)


def side_files(decl: dict) -> list[tuple[str, dict]]:
    """The side files a declaration names that have a schema: (declared path, shape)."""
    found = []
    translations = ((decl.get("captions") or {}).get("translations") or {}).values()
    for spec in translations:
        if isinstance(spec, dict) and isinstance(spec.get("file"), str):
            # a translation table: each take's sentences, in the take's order
            found.append((spec["file"], mapping(LIST)))
    for name, shape in (
        ("cards", CARDS),
        ("highlights", HIGHLIGHTS),
        ("claims", CLAIMS),
    ):
        declared = (decl.get(name) or {}).get("declaration")
        if isinstance(declared, str):
            found.append((declared, shape))
    script = (decl.get("narration") or {}).get("script")
    if isinstance(script, str):
        found.append((script, SCRIPT))
    source = decl.get("source") or {}
    if source.get("kind") == "illustrated" and isinstance(
        source.get("declaration"), str
    ):
        found.append((source["declaration"], STORYBOARD))
    if source.get("kind") == "explainer" and isinstance(source.get("shots"), str):
        found.append((source["shots"], SHOTS))
    return found


_LINE_MARK = table({"name": TEXT, "at": NUMBER}, required=("name", "at"))

#: UR128: the `chapters.json` a chaptered recording leaves beside it, as the product's
#: recording writes it; a key whose value is null is read as absent.
CHAPTERS = table(
    {
        "record": FLAG,
        "language": TEXT,
        "chapters": array(
            table(
                {
                    "title": TEXT,
                    "start": NUMBER,
                    "end": NUMBER,
                    "voice": _LINE_MARK,
                    "result": _LINE_MARK,
                    "highlight": NUMBER,
                    "focus": array(
                        table(
                            {
                                "at": NUMBER,
                                "box": table(
                                    {k: NUMBER for k in ("x", "y", "width", "height")},
                                    required=("x", "y", "width", "height"),
                                ),
                            },
                            required=("at",),
                        )
                    ),
                    "skip": array(
                        table({"from": NUMBER, "to": NUMBER}, required=("from", "to"))
                    ),
                },
                required=("title", "start", "end"),
            )
        ),
    },
    required=("chapters",),
)


def unnulled(value):
    """A JSON value with every null-valued key dropped, as the recording reads it."""
    if isinstance(value, dict):
        return {k: unnulled(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [unnulled(v) for v in value]
    return value


def recording_folders(decl: dict) -> list[str]:
    """Every recording folder a chaptered source declares, in any language."""
    source = decl.get("source") or {}
    if source.get("kind") != "chaptered":
        return []
    found = []
    for key in ("folder", "vertical_folder"):
        value = source.get(key)
        values = value.values() if isinstance(value, dict) else [value]
        found += [v for v in values if isinstance(v, str) and v not in found]
    return found


def check_chapters(decl: dict, resolve) -> list[str]:
    """UR128: each chapters.json a chaptered source's folders hold, against CHAPTERS."""
    found: list[str] = []
    for folder in recording_folders(decl):
        try:
            path = Path(resolve(folder)) / "chapters.json"
        except Exception:  # an undeclared root: the build names it
            continue
        if not path.is_file():
            continue  # not recorded yet: the build says which command records it
        try:
            document = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as broken:
            found.append(f"{path}: is not JSON ({broken})")
            continue
        walk(unnulled(document), CHAPTERS, str(path), "", found)
    return found


def check_side_files(decl: dict, resolve, footage: bool = True) -> list[str]:
    """Every problem inside the side files a declaration names, each with its file.

    `resolve(declared)` turns a declared path into a file; a file that is not there is
    left for the build to report, which says what made it. `footage=False` leaves out
    the checks about what is on screen as a word is said (UR137): `prepare` buys voice
    and builds no cut, so a pointing sentence is refused by the build that shows it."""
    found: list[str] = []
    for declared, shape in side_files(decl):
        try:
            path = Path(resolve(declared))
        except Exception as unresolved:  # an undeclared root: the build names it
            found.append(f"{declared}: {unresolved}")
            continue
        if not path.is_file():
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as broken:
            found.append(f"{path}: is not JSON ({broken})")
            continue
        before = len(found)
        walk(document, shape, str(path), "", found)
        if shape is SCRIPT and len(found) == before:
            found += script_lines(decl, document, str(path))
        kind = {id(SCRIPT): "script", id(CARDS): "cards"}.get(id(shape))
        if kind and len(found) == before:
            from urdido import languages

            found += languages.side(decl, kind, document, str(path))
    from urdido import languages, pointing

    found += check_chapters(decl, resolve)
    found += languages.recordings(decl, resolve)
    if footage:
        found += pointing.problems(decl, resolve)
    return found


#: What a source kind cannot build without.
KIND_NEEDS = {
    "chaptered": ("folder", "recording", "chapters"),
    "scenes": ("listing",),
    "illustrated": ("declaration",),
    "explainer": ("shots",),
    "rendered": ("picture", "timeline"),
}

#: UR126: the other tables a source kind's build reads, each with the keys it reads
#: there, so a declaration `check` passes never dies on a KeyError in the build.
#: `[video] title_languages` is not here: it defaults to `[video] languages`.
KIND_TABLES = {
    "chaptered": {"narration": (), "cards": ("declaration",)},
    "scenes": {"narration": (), "cards": ("declaration",), "video": ("folders",)},
    "illustrated": {
        "narration": (),
        "cards": ("declaration",),
        "video": ("folders",),
    },
    "explainer": {"narration": ()},
    "rendered": {"narration": ()},
}


def a_kind(kind: str) -> str:
    """`a scenes source`, `an explainer source`."""
    return f"{'an' if kind[:1] in 'aeiou' else 'a'} {kind} source"


#: UR127: the declared card lengths, by the assembler field each one sets.
CARD_LENGTHS = {
    "seconds": ("card_seconds",),
    "title": ("title_seconds",),
    "closing": ("closing_seconds", "final_seconds"),
}


def card_lengths(decl: dict, fields: tuple[str, ...]) -> dict:
    """The assembler fields `[cards]` sets among `fields` (UR127); the rest keep their
    defaults."""
    cards = decl.get("cards") or {}
    return {
        field: float(cards[key])
        for key, set_ in CARD_LENGTHS.items()
        if key in cards
        for field in set_
        if field in fields
    }


def lengths_problems(document: dict, file: str) -> list[str]:
    """A card length or a length budget that is not a positive number (UR127)."""
    found = []
    for table_, key in [
        *(("cards", k) for k in CARD_LENGTHS),
        ("video", "max_seconds"),
    ]:
        value = (document.get(table_) or {}).get(key)
        if (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and value <= 0
        ):
            found.append(
                f"{file} [{table_}]: {key} is {value:g}; give it seconds above 0"
            )
    return found


#: UR125: the kinds a video with no narration can be (`[video] silent = true`).
SILENT_KINDS = ("chaptered", "rendered")


def silent_of(document: dict) -> bool:
    return (document.get("video") or {}).get("silent") is True


def kind_tables(document: dict, kind: str, file: str) -> list[str]:
    """What a source kind's build reads that the declaration lacks (UR126); a silent
    video (UR125) reads no [narration] and must not declare one."""
    found = []
    silent = silent_of(document)
    if silent and kind not in SILENT_KINDS:
        found.append(
            f"{file} [video]: {a_kind(kind)} is narrated; silent is for "
            + " and ".join(SILENT_KINDS)
        )
    elif silent and "narration" in document:
        found.append(
            f"{file} [video]: a silent video declares no [narration]; "
            "drop silent or the [narration] table"
        )
    for name, keys in KIND_TABLES.get(kind, {}).items():
        if silent and name == "narration":
            continue
        value = document.get(name)
        if not isinstance(value, dict):
            found.append(f"{file}: {a_kind(kind)} needs a [{name}] table")
            continue
        found += [
            f"{file} [{name}]: {a_kind(kind)} needs {key}"
            for key in keys
            if key not in value
        ]
    return found


#: The `[shorts]` keys a scenes build's `--cut short:<c>` reads; every other key there
#: is `urdido shorts`'s, and one table holds one cutter's keys (UR48).
SELECTION_KEYS = ("declaration",)


def shorts_cutter(shorts: dict) -> str | None:
    """Which cutter a `[shorts]` table declares, or None when it is empty."""
    if not shorts:
        return None
    return "selection" if set(shorts) <= set(SELECTION_KEYS) else "urdido shorts"


def check_shorts(shorts, file: str) -> list[str]:
    """A `[shorts]` that mixes the selection's keys with `urdido shorts`' is refused."""
    if not isinstance(shorts, dict):
        return []
    selection = [k for k in shorts if k in SELECTION_KEYS]
    others = [k for k in shorts if k not in SELECTION_KEYS]
    if not (selection and others):
        return []
    return [
        f"{file} [shorts]: {', '.join(selection)} is a scenes build's selection "
        f"(--cut short:<c>) and {', '.join(others)} belong to urdido shorts; "
        "one [shorts] table declares one cutter"
    ]


#: What each table is for, in one line, for the reference (UR35).
PURPOSE = {
    "video": "The video's name, its languages and, for a variant, its base.",
    "roots": "Folders a `<name>` path starts at, by relative path or `$VAR`.",
    "output": "Where the build writes: `folder` (`video`) and `parts` inside it.",
    "source": "What the video is made of: its `kind` and what that kind reads.",
    "narration": "The script, the folder of bought takes, and an optional tempo.",
    "cards": "The cards' declaration (theme and words), and a browser channel.",
    "music": "The bed under the narration and how far it ducks.",
    "audio": "Loudness target, true-peak ceiling and their margin.",
    "opening": "A chaptered video's opening: animation, footage, photos, site screens.",
    "cuts": "Which extra cuts a chaptered build makes.",
    "captions": "Translated captions, burned-in captions and the player's safe area.",
    "highlights": "Word-timed callouts over the picture, and their fonts.",
    "claims": "The narration's claims, their evidence and how strictly they are held.",
    "description": "The YouTube description: summary, notes, sources, licence, words.",
    "endscreen": "The video the end screen points at, its seconds, up to two cards.",
    "text_checks": "Encoding, glyph and layout checks over the text a video draws.",
    "mark": "A brand mark in a corner through the whole video.",
    "upload": "How `urdido upload` sends a cut to YouTube: privacy, playlist, OAuth.",
    "presenter": "A drawn presenter whose mouth moves with the narration's loudness.",
    "anchors": "Named moments a scene can be timed against.",
    "qa": "How the final verification treats a flash.",
    "publish": "Where the transcript and stills are published.",
    "resolve": "The DaVinci Resolve project's settings.",
    "thumbnail": "The thumbnail: layout, pictures, words, published title, pair check.",
    "shorts": "YouTube Shorts: the scenes selection, or `urdido shorts` cuts.",
    "record": "The steps `urdido record` runs to record a scene video.",
    "instances": "Product instances a recording runs against, by name.",
    "terminal": "A terminal scene's commands, run for real by `urdido terminal`.",
    "page": "A page filmed by `urdido page`, each quoted sentence highlighted.",
}


def reference() -> str:
    """The declaration reference, from the schema (`docs/specs/declaration.md`)."""

    def keys_of(shape) -> list[str]:
        if shape is ANY:
            return []
        if "type" in shape:
            if "default" in shape:
                kinds = "".join(
                    f", {json.dumps(v)} for {k}"
                    for k, v in shape.get("by_kind", {}).items()
                )
                default = json.dumps(shape["default"])
                return [f"a {shape['type']}, {default} if absent{kinds}"]
            return [f"a {shape['type']}"]
        if "array" in shape:
            return keys_of(shape["array"])
        if "map" in shape:
            return ["*any name*"]
        required = set(shape["required"])
        return [
            f"`{k}`" + (" (required)" if k in required else "") for k in shape["keys"]
        ]

    out = [
        "# The declaration",
        "",
        "Generated by `urdido check --reference` from the schema in",
        "`src/urdido/declaration.py`; do not edit it by hand.",
        "",
        "A video is one `video.toml`. `urdido check <video.toml>` refuses a key no",
        "table takes, with the nearest valid name, and `urdido build` runs the same",
        "check first.",
        "`urdido check --schema` prints the JSON Schema an editor can complete from.",
        "",
        "## Source kinds",
        "",
    ]

    def tables_of(kind: str) -> str:
        parts = [
            f"`[{name}]`" + (f" ({', '.join(f'`{k}`' for k in keys)})" if keys else "")
            for name, keys in KIND_TABLES.get(kind, {}).items()
        ]
        return f", and {', '.join(parts)}" if parts else ""

    out += [
        f"- `{kind}` needs " + ", ".join(f"`{k}`" for k in needs) + tables_of(kind)
        for kind, needs in KIND_NEEDS.items()
    ]
    out += [
        "",
        "## Shorts cutters",
        "",
        "`[shorts]` declares one of two cutters, never both:",
        "",
        "- the scenes selection, cut by `urdido build --cut short:<c>`: "
        + ", ".join(f"`{k}`" for k in SELECTION_KEYS)
        + " and nothing else;",
        "- `urdido shorts`: every other key in the table below.",
    ]
    for name, shape in SCHEMA["keys"].items():
        out += ["", f"## [{name}]", "", PURPOSE.get(name, ""), ""]
        if shape is ANY or "map" in shape:
            out.append("Any key, each a name of your own.")
            continue
        for key, sub in shape["keys"].items():
            mark = " (required)" if key in shape["required"] else ""
            inner = keys_of(sub)
            out.append(f"- `{key}`{mark}" + (": " + ", ".join(inner) if inner else ""))
    out += side_reference()
    return "\n".join(out).rstrip() + "\n"


#: UR128: the side files the reference documents, each with the key that names it.
SIDE_FILES = (
    ("The narration script", "`[narration] script`", "SCRIPT"),
    ("The cards", "`[cards] declaration`", "CARDS"),
    ("The storyboard", "an illustrated video's `[source] declaration`", "STORYBOARD"),
    ("The shots", "an explainer's `[source] shots`", "SHOTS"),
    ("The highlights", "`[highlights] declaration`", "HIGHLIGHTS"),
    ("The claims", "`[claims] declaration`", "CLAIMS"),
    ("A recording's chapters", "a chaptered recording's `chapters.json`", "CHAPTERS"),
)


WORDED_TYPES = {
    "number": "a number",
    "string": "a text",
    "boolean": "true or false",
    "array": "a list",
}


def nested(shape, depth: int) -> list[str]:
    """A side file's keys as nested bullets, as deep as the schema shapes them."""
    pad = "  " * depth
    if shape is ANY or "type" in shape:
        return []
    if "array" in shape:
        return nested(shape["array"], depth)
    if "map" in shape:
        inner = shape["map"]
        if inner is ANY or "type" in inner or not nested(inner, depth + 1):
            return []
        return [f"{pad}- *any name*:", *nested(inner, depth + 1)]
    out = []
    for key, sub in shape["keys"].items():
        mark = " (required)" if key in shape["required"] else ""
        kind = ""
        if sub is LANGUAGES:
            kind = ": a text per language"
        elif sub is not ANY and "type" in sub:
            kind = ": " + WORDED_TYPES[sub["type"]]
        elif sub is not ANY and "array" in sub:
            kind = ": a list"
        elif sub is not ANY and "map" in sub:
            kind = ": a table of names of your own"
        out.append(f"{pad}- `{key}`{mark}{kind}")
        out += nested(sub, depth + 1)
    return out


def side_reference() -> list[str]:
    out = [
        "",
        "## The side files",
        "",
        "The JSON files a declaration names. `urdido check` follows the",
        "declaration into each one and refuses a key its shape does not take, as it",
        "does in `video.toml`.",
    ]
    for title, named_by, schema in SIDE_FILES:
        out += ["", f"### {title}", "", f"Named by {named_by}.", ""]
        out += nested(globals()[schema], 0)
        if schema == "CARDS":
            out += ["", "The colours, each a CSS colour:", ""]
            out += [f"- `{k}`: {v}" for k, v in CARD_COLORS.items()]
            out += [
                "",
                "`words` holds a table per language (or per set, then per language, "
                "where `[cards] words` names the set), each with:",
                "",
            ]
            out += [f"- `{k}`: {v}" for k, v in CARD_WORDS.items()]
        if schema == "CHAPTERS":
            out += [
                "",
                "The product's recording writes it: `record` true for a",
                "recording (not a test run), `language` the store it played in, and",
                "per chapter a `title` that starts with its number (`3. Asks...`), its",
                "`start` and `end` in seconds, the `voice` and `result` lines (`name`,",
                "`at`), the `highlight` second, the `focus` boxes and the `skip`",
                "spans. A null value is absent.",
            ]
    return out


def check_document(document: dict, path: Path) -> list[str]:
    """Every problem in a read declaration, then in the side files it names.

    The side files are checked only once the declaration passes, through the roots it
    declares; a root read from the environment is not resolved here."""
    problems = check(document, str(path))
    if problems:
        return problems
    return check_side_files(document, resolver(document, path))


def resolver(document: dict, path: Path):
    """How `check` turns a declared path into a file: through the roots the declaration
    declares, a root read from the environment refused as unresolvable."""
    from urdido.project import roots_of

    here = path.resolve().parent
    roots = roots_of(here, document, env={})

    def resolve(declared: str) -> Path:
        for name, root in roots.items():
            if declared.startswith(f"<{name}>"):
                return Path(declared.replace(f"<{name}>", root))
        if declared.startswith("<"):
            raise ValueError("starts at a root this check cannot resolve")
        return here / declared

    return resolve


def check_file(path: str | Path) -> list[str]:
    """Every problem in a video.toml and its side files; empty when it passes (UR49).

    An unreadable file or bad TOML is refused as a `DeclarationError`."""
    path = Path(path)
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, tomllib.TOMLDecodeError) as unreadable:
        from urdido.errors import DeclarationError

        raise DeclarationError(f"{path}: {unreadable}") from None
    return check_document(document, path)


def check(document: dict, file: str = "video.toml") -> list[str]:
    """Every problem in a declaration, each naming its file and table."""
    found: list[str] = []
    walk(document, SCHEMA, file, "", found)
    source = document.get("source")
    if isinstance(source, dict) and "kind" in source:
        from urdido.pipelines import kinds

        kind = source["kind"]
        known = kinds()
        if kind not in known:
            found.append(
                f"{file} [source]: kind is {kind!r}; it is one of "
                + ", ".join(sorted(known))
            )
        else:
            for key in KIND_NEEDS.get(kind, ()):
                if key not in source:
                    found.append(f"{file} [source]: {a_kind(kind)} needs {key}")
            found += kind_tables(document, kind, file)
    found += check_shorts(document.get("shorts"), file)
    found += lengths_problems(document, file)
    if not found:
        from urdido import endscreen, languages

        found += endscreen.problems(document, file)
        found += languages.declaration(document, file)
    return found


def walk(value, shape, file: str, where: str, found: list[str]) -> None:
    if shape is ANY:
        return
    label = f"[{where}]" if where else "the top level"
    if "type" in shape:
        if not typed_ok(value, shape["type"]):
            found.append(
                f"{file} {label}: is {value!r}, and it takes a {shape['type']}"
            )
        return
    if "array" in shape:
        if not isinstance(value, list):
            found.append(f"{file} {label}: is a list of tables")
            return
        for item in value:
            walk(item, shape["array"], file, where, found)
        return
    if not isinstance(value, dict):
        found.append(f"{file} {label}: is a table")
        return
    if "map" in shape:
        for name, item in value.items():
            if name == "_" and isinstance(item, str):
                continue  # a note for the reader, as the translation tables carry
            walk(item, shape["map"], file, f"{where}.{name}" if where else name, found)
        return
    keys = shape["keys"]
    for key, item in value.items():
        if key not in keys:
            near = get_close_matches(key, list(keys), n=1, cutoff=0.6)
            hint = (
                f"; did you mean {near[0]}?"
                if near
                else f"; it takes {', '.join(keys)}"
            )
            found.append(f"{file} {label}: unknown key {key}{hint}")
            continue
        walk(item, keys[key], file, f"{where}.{key}" if where else key, found)
    for key in shape["required"]:
        if key not in value:
            found.append(f"{file} {label}: needs {key}")


def json_schema(shape=SCHEMA):
    """The schema as JSON Schema (draft 2020-12), for editors and the reference docs."""
    if shape is ANY:
        return {}
    if "type" in shape:
        return {k: shape[k] for k in ("type", "default") if k in shape}
    if "array" in shape:
        return {"type": "array", "items": json_schema(shape["array"])}
    if "map" in shape:
        return {"type": "object", "additionalProperties": json_schema(shape["map"])}
    out = {
        "type": "object",
        "additionalProperties": False,
        "properties": {key: json_schema(item) for key, item in shape["keys"].items()},
    }
    if shape["required"]:
        out["required"] = list(shape["required"])
    return out


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="urdido check")
    p.add_argument("declaration", nargs="?")
    p.add_argument("--schema", action="store_true", help="print the JSON Schema")
    p.add_argument("--reference", action="store_true", help="print the reference")
    args = p.parse_args(argv)
    if args.reference:
        sys.stdout.write(reference())
        return 0
    if args.schema:
        document = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "urdido video.toml",
            **json_schema(),
        }
        print(json.dumps(document, indent=2))
        return 0
    if not args.declaration:
        p.error("name a video.toml, or ask for --schema")
    path = Path(args.declaration)
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, tomllib.TOMLDecodeError) as unreadable:
        print(f"{path}: {unreadable}", file=sys.stderr)
        return 1
    problems = check_document(document, path)
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print(f"{path}: passes")
        from urdido.stale import of_declaration

        for cut in of_declaration(document, path):
            print(f"stale: {cut}")
        from urdido.narration_words import unheard

        try:
            resolve = resolver(document, path)
        except Exception:  # a root the environment holds: the build resolves it
            resolve = None
        for take in unheard(document, resolve, str(path)) if resolve else []:
            print(f"words: {take}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
