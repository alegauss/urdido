"""A footage file's index, measured once and kept beside it (UR93).

    urdido footage footage/src/dolmen.mp4 [more files]

One ffmpeg pass reads a file's shot cuts (`select='gt(scene,…)'`), its black stretches
(`blackdetect`) and its still ones (`freezedetect`, a logo or a card held). The answer
is kept beside the file as `<file>.index.json`, keyed by the file's sha256, so a file
the store replaces is measured again and an unchanged one never is.

UR77's `at = "auto"` reads its black and still spans from this index, so a trailer is
measured once however many shots take from it.

    urdido footage footage/src/dolmen.mp4 --describe

`--describe` (or a shot that asks for one) adds to each shot a key frame and what the
provider's local vision model says it shows, so a shot's `at` or `moment` can name what
it wants instead of a second:

    { "src": "dolmen", "moment": { "find": "the big monster" }, "word": "bicho" }

A store trailer closes on a card (its logo, the price, "wishlist now"), and a loop or a
shot that runs to the clip's end plays it (UR96). The index's `end` names where that
card starts and how it was found, in order of trust: a shot the vision model describes
as a logo, title or store card (`described`), a still picture that holds to the end
(`still`), or the last cut or black frame 25 to 4 seconds from the end (`scene`, shown
as a hint and never cut by alone: a fade to the logo leaves no cut, and a short clip's
last cut is no card). Confirm it, or say the clip has none:

    urdido footage footage/src/dolmen.mp4 --end 68.9
    urdido footage footage/src/dolmen.mp4 --end none

`at = "auto"`, an explainer shot's footage and a clip looped under a card all stop
before it.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from urdido.errors import Refused
from urdido.window import BLACK, FROZEN, intervals

#: How different a frame must be from the one before it to open a new shot.
SCENE = 0.3
#: A shot shorter than this is merged into the one before it (a flash, a dissolve).
SHORTEST = 0.5
#: The index's shape; an index kept beside a file in an older one is measured again.
VERSION = 2
#: How far from the end a closing card is looked for, and how close to the end a change
#: is the card's own fade out rather than its start (Jogarei's measures, JO372).
CARD_WINDOW, CARD_TAIL = 25.0, 4.0
#: Words a vision model's description of a closing card holds.
CARD_WORDS = ("logo", "title card", "end card", "wishlist", "release date",
              "available now", "coming soon", "store page", "store badge")  # fmt: skip
_SHOWN = re.compile(r"Parsed_showinfo.*?pts_time:\s*([\d.]+)")
_LENGTH = re.compile(r"Duration:\s*(\d+):(\d+):([\d.]+)")


def measured(file: str) -> str:
    """ffmpeg's report of a whole file: its scene changes, black and frozen frames."""
    return subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            file,
            "-vf",
            f"{BLACK},{FROZEN},select='gt(scene,{SCENE})',showinfo",
            "-an",
            "-f",
            "null",
            "-",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stderr


def length_of(log: str) -> float:
    found = _LENGTH.search(log)
    if not found:
        return 0.0
    h, m, s = found.groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def shots(log: str, length: float) -> list[dict]:
    """The shots between the cuts a log names, a cut too close to the last ignored."""
    edges = [0.0]
    for at in sorted(float(t) for t in _SHOWN.findall(log)):
        if at - edges[-1] >= SHORTEST and length - at >= SHORTEST:
            edges.append(at)
    edges.append(length)
    return [
        {"start": round(a, 3), "end": round(b, 3)}
        for a, b in zip(edges, edges[1:], strict=False)
    ]


def read(log: str, sha: str) -> dict:
    """An index from an ffmpeg log: shots, and the black and still spans apart."""
    length = length_of(log)
    black = intervals("\n".join(line for line in log.splitlines() if "black_" in line))
    still = intervals("\n".join(line for line in log.splitlines() if "freeze_" in line))

    def spans(found):
        return [[round(a, 3), round(min(b, length), 3)] for a, b in found]

    found = {
        "version": VERSION,
        "sha256": sha,
        "length": round(length, 3),
        "shots": shots(log, length),
        "black": spans(black),
        "still": spans(still),
    }
    found["end"] = closing(found)
    return found


def closing(found: dict) -> dict | None:
    """UR96: where the clip's closing card starts, and how that was found."""
    length = found["length"]
    first = length - CARD_WINDOW
    described = []
    for shot in reversed(found["shots"]):
        said = f"{shot.get('shows', '')} {shot.get('text', '')}".casefold()
        if shot["start"] < first or not any(word in said for word in CARD_WORDS):
            break
        described.append(shot)
    if described:
        return {"at": described[-1]["start"], "by": "described"}
    for a, b in found["still"]:
        if b >= length - 0.1 and a >= first:
            return {"at": a, "by": "still"}
    events = [s["start"] for s in found["shots"][1:]] + [a for a, _ in found["black"]]
    near = [at for at in events if first <= at <= length - CARD_TAIL]
    return {"at": round(max(near), 3), "by": "scene"} if near else None


def beside(file) -> Path:
    return Path(str(file) + ".index.json")


def index(file, log: str | None = None) -> dict:
    """A footage file's index: the one beside it while the file is unchanged, else
    measured and written there."""
    from urdido.cache import file_hash

    sha = file_hash(file)
    kept = beside(file)
    cached = None
    if kept.is_file():
        try:
            cached = json.loads(kept.read_text("utf-8"))
        except ValueError:
            cached = None
    same = bool(cached) and cached.get("sha256") == sha
    if log is None and same and cached.get("version") == VERSION:
        return cached
    found = read(measured(str(file)) if log is None else log, sha)
    if cached and cached.get("sha256") == sha:
        # what a person confirmed, and what the model said, outlive a new measure
        if (cached.get("end") or {}).get("by") == "eye":
            found["end"] = cached["end"]
        said = {s["start"]: s for s in cached.get("shots", []) if "shows" in s}
        for shot in found["shots"]:
            shot.update({k: v for k, v in said.get(shot["start"], {}).items()
                         if k in ("key", "shows", "text")})  # fmt: skip
    keep(file, found)
    return found


#: How a closing card is known well enough to cut before it; a `scene` guess is shown,
#: for a person to confirm with `--end`, and never steers a cut by itself.
TRUSTED = ("eye", "described", "still")


def trusted_end(found: dict) -> float | None:
    end = found.get("end") or {}
    if end.get("by") in TRUSTED and end.get("at") is not None:
        return float(end["at"])
    return None


def end_of(file) -> float | None:
    """The second the clip's closing card starts, where it is known well enough."""
    return trusted_end(index(file))


def usable(file) -> float:
    """The seconds of a clip before its closing card: all of it where it has none."""
    found = index(file)
    end = trusted_end(found)
    return end if end is not None else float(found["length"])


def confirm(file, at: float | None) -> dict:
    """A closing card confirmed by eye (`at`), or the clip seen to have none."""
    found = index(file)
    if at is not None and not 0 < at < found["length"]:
        raise Refused(f"{file}: --end {at:g} is not inside its {found['length']:g} s")
    found["end"] = {"at": at, "by": "eye"}
    keep(file, found)
    return found


def bad(file) -> list[tuple[float, float]]:
    """The black and still spans of a file, merged and in order, from its index."""
    found = index(file)
    merged: list[tuple[float, float]] = []
    card = trusted_end(found)
    tail = [(card, found["length"])] if card is not None else []
    for a, b in sorted([*map(tuple, found["black"] + found["still"]), *tail]):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def keep(file, found: dict) -> None:
    beside(file).write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")


def describe(file, root, ask=None) -> dict:
    """The index with each shot's key frame (its middle second, `key`) and what a local
    vision model says that frame shows (`shows`) and the words on it (`text`), asked
    of the provider once and kept in the index. A frame the model
    could not read is asked again next time."""
    found = index(file)
    missing = [shot for shot in found["shots"] if "shows" not in shot]
    if not missing:
        return found
    root, path = Path(root).resolve(), Path(file).resolve()
    if not path.is_relative_to(root):
        raise Refused(
            f"{file}: footage outside {root} cannot be described; keep it under the "
            "video's folder"
        )
    if ask is None:
        from urdido.providers import shows as ask
    seconds = [round((shot["start"] + shot["end"]) / 2, 3) for shot in missing]
    answer = ask(root, path.relative_to(root).as_posix(), seconds)
    read = {round(float(frame["at"]), 3): frame for frame in answer.get("frames", [])}
    for shot, at in zip(missing, seconds, strict=True):
        shot["key"] = at
        if at in read:
            shot["shows"] = read[at].get("shows", "")
            shot["text"] = read[at].get("text", "")
    if (found.get("end") or {}).get("by") != "eye":
        found["end"] = closing(found)  # a described card outranks a guessed one
    keep(file, found)
    return found


#: A phrase's words shorter than this (the, a, of, o, um) say nothing about a shot.
SHORT = 4


def _words(text: str) -> list[str]:
    from urdido.keywords import fold

    return [w for w in (fold(word) for word in re.split(r"\s+", text)) if w]


def score(phrase: str, shot: dict) -> float:
    """The share of the phrase's words a shot's description or on-screen text holds (a
    word matches one that starts with it or that it starts with: monster, monsters).
    Short words are left out, unless the phrase has nothing else."""
    wanted = [w for w in _words(phrase) if len(w) >= SHORT] or _words(phrase)
    said = _words(f"{shot.get('shows', '')} {shot.get('text', '')}")
    if not wanted:
        return 0.0
    hits = sum(any(w.startswith(s) or s.startswith(w) for s in said) for w in wanted)
    return hits / len(wanted)


def find(file, phrase: str, root, ask=None) -> dict:
    """The shot of `file` whose description best holds `phrase` (the first such, where
    two tie), refused with the shots it read where none holds a word of it."""
    shots = describe(file, root, ask)["shots"]
    card = end_of(file)
    if card is not None:
        shots = [shot for shot in shots if shot["start"] < card]
    ranked = sorted(shots, key=lambda shot: -score(phrase, shot))
    if not ranked or score(phrase, ranked[0]) == 0:
        seen = "; ".join(
            f"{shot['start']:g}-{shot['end']:g} s: {shot.get('shows') or 'unread'}"
            for shot in shots[:6]
        )
        raise Refused(
            f"{file}: no shot shows {phrase!r}; the shots read as {seen}. Name what "
            "one of them shows, or type the second"
        )
    return ranked[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument(
        "--describe",
        action="store_true",
        help="also ask the local vision model what each shot's key frame shows",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("."),
        help="the provider project the files are in",
    )
    parser.add_argument(
        "--end",
        help="the second the clip's closing card starts, confirmed by eye, or none",
    )
    args = parser.parse_args(argv)
    if args.end is not None:
        if len(args.files) != 1:
            parser.error("--end confirms one file's card")
        at = None if args.end == "none" else float(args.end)
        confirm(args.files[0], at)
        print(f"{args.files[0]}: closing card {args.end} (confirmed by eye)")
        return 0
    for file in args.files:
        if not file.is_file():
            print(f"{file}: no such file")
            return 1
        found = describe(file, args.root) if args.describe else index(file)
        if args.describe:
            for shot in found["shots"]:
                print(f"  {shot['start']:g}-{shot['end']:g} s: {shot.get('shows', '')}")
        end = found.get("end") or {}
        card = (
            f"closing card at {end['at']:g} s ({end['by']})"
            if end.get("at") is not None
            else "no closing card"
        )
        print(
            f"{file}: {len(found['shots'])} shots over {found['length']:g} s, "
            f"{len(found['black'])} black and {len(found['still'])} still stretches, "
            f"{card}; {beside(file)}"
        )
    return 0
