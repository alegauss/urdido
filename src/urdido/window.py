"""Where a clip's real footage starts, measured rather than typed (UR77).

A store trailer opens on black, a rating card or a studio's logo before its footage. A
shot whose `at` is `"auto"` asks for the first stretch of the length it needs that
crosses no black interval and no frozen picture (a logo or a card held still), read by
ffmpeg's `blackdetect` and `freezedetect`. The second it chose is written in the plan,
so a person reading `--plan` sees it and can type another.
"""

from __future__ import annotations

import re
import subprocess

from urdido.errors import Refused

#: ffmpeg's thresholds: a picture this dark is black, and one that changes this little
#: for this long is frozen.
BLACK = "blackdetect=d=0.2:pix_th=0.10"
FROZEN = "freezedetect=n=0.003:d=0.5"
_BLACK = re.compile(r"black_start:([\d.]+)\s+black_end:([\d.]+)")
_FREEZE_START = re.compile(r"freeze_start: ([\d.]+)")
_FREEZE_END = re.compile(r"freeze_end: ([\d.]+)")


def intervals(log: str) -> list[tuple[float, float]]:
    """The black and frozen spans an ffmpeg log names, merged and in order."""
    spans = [(float(a), float(b)) for a, b in _BLACK.findall(log)]
    starts = [float(s) for s in _FREEZE_START.findall(log)]
    ends = [float(e) for e in _FREEZE_END.findall(log)]
    for i, start in enumerate(starts):
        spans.append((start, ends[i] if i < len(ends) else float("inf")))
    merged: list[tuple[float, float]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def first_clean(
    bad: list[tuple[float, float]], need: float, length: float
) -> float | None:
    """The first second from which `need` seconds cross no bad span, or None."""
    for start in [0.0, *(b for _, b in bad)]:
        end = start + need
        if end > length + 1e-6:
            return None
        if not any(a < end and b > start for a, b in bad):
            return round(start, 3)
    return None


def measured(file: str) -> str:
    """ffmpeg's black and freeze report over a whole file."""
    done = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            file,
            "-vf",
            f"{BLACK},{FROZEN}",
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
    )
    return done.stderr


def window(file: str, need: float, length: float, log: str | None = None) -> float:
    """The second a shot of `need` source seconds starts at in `file`, past its black
    lead-in, logos and still cards; refused by name when no such stretch exists."""
    bad = intervals(measured(file) if log is None else log)
    start = first_clean(bad, need, length)
    if start is None:
        raise Refused(
            f"{file}: no {need:.1f} s stretch free of black and still frames; "
            "type the shot's at, or ask for a shorter dur"
        )
    return start
