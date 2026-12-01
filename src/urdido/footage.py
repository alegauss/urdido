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

    return {
        "sha256": sha,
        "length": round(length, 3),
        "shots": shots(log, length),
        "black": spans(black),
        "still": spans(still),
    }


def beside(file) -> Path:
    return Path(str(file) + ".index.json")


def index(file, log: str | None = None) -> dict:
    """A footage file's index: the one beside it while the file is unchanged, else
    measured and written there."""
    from urdido.cache import file_hash

    sha = file_hash(file)
    kept = beside(file)
    if log is None and kept.is_file():
        try:
            cached = json.loads(kept.read_text("utf-8"))
            if cached.get("sha256") == sha:
                return cached
        except ValueError:
            pass
    found = read(measured(str(file)) if log is None else log, sha)
    keep(file, found)
    return found


def bad(file) -> list[tuple[float, float]]:
    """The black and still spans of a file, merged and in order, from its index."""
    found = index(file)
    merged: list[tuple[float, float]] = []
    for a, b in sorted(map(tuple, found["black"] + found["still"])):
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
    args = parser.parse_args(argv)
    for file in args.files:
        if not file.is_file():
            print(f"{file}: no such file")
            return 1
        found = describe(file, args.root) if args.describe else index(file)
        if args.describe:
            for shot in found["shots"]:
                print(f"  {shot['start']:g}-{shot['end']:g} s: {shot.get('shows', '')}")
        print(
            f"{file}: {len(found['shots'])} shots over {found['length']:g} s, "
            f"{len(found['black'])} black and {len(found['still'])} still stretches; "
            f"{beside(file)}"
        )
    return 0
