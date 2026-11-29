"""A footage file's index, measured once and kept beside it (UR93).

    urdido footage footage/src/dolmen.mp4 [more files]

One ffmpeg pass reads a file's shot cuts (`select='gt(scene,…)'`), its black stretches
(`blackdetect`) and its still ones (`freezedetect`, a logo or a card held). The answer
is kept beside the file as `<file>.index.json`, keyed by the file's sha256, so a file
the store replaces is measured again and an unchanged one never is.

UR77's `at = "auto"` reads its black and still spans from this index, so a trailer is
measured once however many shots take from it.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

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
    kept.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)
    for file in args.files:
        if not file.is_file():
            print(f"{file}: no such file")
            return 1
        found = index(file)
        print(
            f"{file}: {len(found['shots'])} shots over {found['length']:g} s, "
            f"{len(found['black'])} black and {len(found['still'])} still stretches; "
            f"{beside(file)}"
        )
    return 0
