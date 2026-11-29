"""UR3: the end screen and the cards a published video points at, planned by the build.

`[endscreen]` declares the video that continues the subject (`next`, its `title` for
the person setting it), how many of the last seconds the end screen covers (`seconds`,
5 to 20), whether it holds a subscribe element, and up to two cards, each at a second
of the cut. The build checks them against the cut it planned and writes
`<name>.<language>.endscreen.json` beside the description, so the end screen and the
cards are set in Studio in one pass. The rules it keeps (youtube-agent-pro's
yt-endscreen, read 2026-11-12): `next` continues the subject, never just the newest
upload; a card goes just before a drop on the retention curve, never on a peak; and the
narration's last line sets the next video up rather than asking for a like.

The end screen needs its seconds free of text: an explainer's closing words stop where
it starts, and its closing hold (`[source] end`) must cover it, with room for the
closing words before it when they are declared. A scenes, illustrated or chaptered
video ends on a card drawn to its last frame, so its full cut gains a tail of that many
seconds on the cards' backdrop, with no words, after the last card.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

#: YouTube's bounds: an end screen covers 5 to 20 s, and a video takes up to 5 cards,
#: of which the rules urdido keeps allow 2 (one before each known drop, never more).
SHORTEST, LONGEST, CARDS = 5.0, 20.0, 2
#: The closing words' least time on screen before the end screen covers the frame.
CLOSING_WORDS = 2.0
#: The kinds whose last seconds the build can leave free of text: the explainer within
#: its closing hold, the others by a tail on the cards' backdrop after the last card.
PLANNED = ("explainer", "scenes", "illustrated", "chaptered")


def problems(document: dict, file: str = "video.toml") -> list[str]:
    """Every problem in a declaration's `[endscreen]`, read without the cut."""
    from urdido.declaration import setting

    shown = document.get("endscreen")
    if not isinstance(shown, dict):
        return []
    found = []
    where = f"{file} [endscreen]"
    kind = (document.get("source") or {}).get("kind")
    if kind not in PLANNED:
        found.append(
            f"{where}: a {kind} video has no end screen planned; it is one of "
            f"{', '.join(PLANNED)}"
        )
    seconds = setting(document, "endscreen", "seconds")
    if not SHORTEST <= seconds <= LONGEST:
        found.append(
            f"{where}: seconds is {seconds}; an end screen covers "
            f"{SHORTEST:g} to {LONGEST:g} s"
        )
    cards = shown.get("cards") or []
    if len(cards) > CARDS:
        found.append(
            f"{where}: {len(cards)} cards; at most {CARDS}, each before a known drop"
        )
    for card in cards:
        if isinstance(card.get("at"), (int, float)) and card["at"] < 0:
            found.append(f"{where}: a card at {card['at']} s is before the cut starts")
    if kind == "explainer":
        hold = setting(document, "source", "end")
        closing = (document.get("source") or {}).get("closing") or {}
        words = any(any(v for v in (c or {}).values()) for c in closing.values())
        needed = seconds + (CLOSING_WORDS if words else 0)
        if hold < needed - 1e-9:
            found.append(
                f"{where}: the end screen covers the last {seconds:g} s, but "
                f"[source] end holds {hold:g} s after the last line"
                + (
                    f" and the closing words need {CLOSING_WORDS:g} s before it"
                    if words
                    else ""
                )
                + f"; raise [source] end to {needed:g} or lower [endscreen] seconds"
            )
    return found


def in_language(value, language: str, field: str):
    """A text, or a table of them by language, in `language` (refused without it)."""
    from urdido.publish.description import in_language as chosen

    return chosen(value, language, field, "endscreen")


def stamp(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60}:{whole % 60:02}"


#: Seconds a card stands before the drop it is placed against (UR85).
BEFORE_DROP = 3.0
_DROP = re.compile(r"^drop:(\d+)$")


def card_second(at, report: dict | None, length: float) -> float:
    """A card's second: a typed one, or `drop:N`, read off the retention report kept
    for this cut (UR85): `BEFORE_DROP` seconds before its N-th largest drop."""
    if not isinstance(at, str):
        return float(at)
    found = _DROP.match(at)
    if not found:
        raise ValueError(f"endscreen: a card's at is a second or drop:<n>, not {at!r}")
    if report is None:
        raise ValueError(
            f"endscreen: a card at {at} reads [endscreen] retention, the report "
            "urdido retention --out kept for this cut"
        )
    if abs(float(report.get("length", 0)) - length) > 0.5:
        raise ValueError(
            f"endscreen: the retention report is of a {report.get('length')} s cut, "
            f"this one is {length:.1f} s; read the curve of this cut again"
        )
    n = int(found.group(1))
    drops = sorted(report.get("cliffs") or [], key=lambda c: -c["points"])
    if not 1 <= n <= len(drops):
        raise ValueError(
            f"endscreen: the retention report has {len(drops)} drops, no {at}"
        )
    return max(0.0, float(drops[n - 1]["at"]) - BEFORE_DROP)


def plan(
    shown: dict,
    language: str,
    length: float,
    seconds: float,
    subscribe: bool,
    report: dict | None = None,
) -> dict:
    """Where the end screen and each card go in a cut of `length` seconds.

    A cut shorter than its end screen, and a card the end screen would cover, are
    refused: Studio shows no card during an end screen. A card at `drop:N` is read off
    the retention `report` (UR85)."""
    starts = length - seconds
    if starts <= 0:
        raise ValueError(
            f"endscreen: the cut is {length:.1f} s, shorter than its "
            f"{seconds:g} s end screen"
        )
    cards = []
    for card in shown.get("cards") or []:
        at = card_second(card["at"], report, length)
        if at >= starts:
            raise ValueError(
                f"endscreen: a card at {at:g} s falls in the end screen, "
                f"which starts at {starts:.1f} s ({stamp(starts)}); move it before"
            )
        cards.append(
            {
                "at": at,
                **({"drop": card["at"]} if isinstance(card["at"], str) else {}),
                "stamp": stamp(at),
                "url": card["url"],
                "title": in_language(card.get("title", ""), language, "card title"),
            }
        )
    return {
        "next": {
            "url": shown["next"],
            "title": in_language(shown.get("title", ""), language, "title"),
        },
        "subscribe": subscribe,
        "seconds": seconds,
        "from": round(starts, 3),
        "from_stamp": stamp(starts),
        "cards": sorted(cards, key=lambda c: c["at"]),
    }


def seconds_of(decl: dict) -> float:
    """The seconds the declared end screen covers, 0 where none is declared."""
    from urdido.declaration import setting

    return (
        float(setting(decl, "endscreen", "seconds")) if decl.get("endscreen") else 0.0
    )


def report_of(shown: dict, language: str, resolve) -> dict | None:
    """The retention report `[endscreen] retention` names for this language, or None;
    one it names that is not there is refused by name (UR85)."""
    declared = in_language(shown.get("retention"), language, "retention")
    if not declared:
        return None
    file = Path(resolve(declared)) if resolve else Path(declared)
    if not file.is_file():
        raise ValueError(
            f"endscreen: no retention report at {file}; "
            "urdido retention --out writes it"
        )
    return json.loads(file.read_text(encoding="utf-8"))


def planned(decl: dict, language: str, length: float, resolve=None) -> dict | None:
    """The declared end screen planned in a cut of `length` s (None where none is
    declared); a card it covers, or a cut too short for it, is refused by name."""
    if not decl.get("endscreen"):
        return None
    from urdido.declaration import setting
    from urdido.errors import Refused

    try:
        return plan(
            decl["endscreen"],
            language,
            length,
            seconds_of(decl),
            setting(decl, "endscreen", "subscribe"),
            report_of(decl["endscreen"], language, resolve),
        )
    except ValueError as refused:
        raise Refused(str(refused)) from None


def write(out: Path, name: str, planned: dict) -> Path:
    """`<name>.endscreen.json` beside the description, written whole or not at all."""
    file = out / f"{name}.endscreen.json"
    pending = file.with_suffix(".json.tmp")
    try:
        pending.write_text(
            json.dumps(planned, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(pending, file)
    finally:
        pending.unlink(missing_ok=True)
    return file
