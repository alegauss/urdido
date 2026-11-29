"""Takes timed by their sound, and two that overlap refused in the plan (UR87).

A take placed by its transcript's word times can end later than its last word says: a
transcriber that writes "R$ 99,00" as digits squeezed four seconds of speech into one,
and the next take started while the price was still said. urdido places a take by its
file's length, and this holds every plan to the takes' own sound: each take's speech is
where its samples rise above `LEVEL` (ffmpeg's `silencedetect`), its lead-in and tail
of silence left out. Two takes of one language whose speech overlaps are refused,
naming both lines and the seconds; with `[narration] breath`, a pause shorter than it is
refused too. Word times stay for captions and for pinning moments, never for where a
take ends.
"""

from __future__ import annotations

import re
import subprocess
from functools import lru_cache
from pathlib import Path

from urdido.errors import Refused

LEVEL = "-40dB"
_START = re.compile(r"silence_start: (-?[\d.]+)")
_END = re.compile(r"silence_end: ([\d.]+)")


def edges(log: str, length: float) -> tuple[float, float]:
    """Where speech starts and ends inside a take, from ffmpeg's silence report: a
    silence from 0 is the lead-in, one running to the end is the tail."""
    starts = [float(s) for s in _START.findall(log)]
    ends = [float(e) for e in _END.findall(log)]
    first, last = 0.0, length
    if starts and starts[0] <= 0.01 and ends:
        first = ends[0]
    if starts and (len(ends) < len(starts) or ends[-1] >= length - 0.01):
        last = starts[-1]
    return first, max(first, last)


@lru_cache(maxsize=512)
def sound(file: str, length: float) -> tuple[float, float]:
    """A take's speech, in seconds from its start."""
    done = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            file,
            "-af",
            f"silencedetect=n={LEVEL}:d=0.1",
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
    return edges(done.stderr, length)


def placed_takes(data: dict) -> dict[str, list[dict]]:
    """Each language's placed takes (`at`, `length`, `file`) from a plan: a timeline
    plan's `spoken`, or an explainer plan's `segments`."""
    if data.get("spoken"):
        return {lang: list(takes) for lang, takes in data["spoken"].items() if takes}
    if data.get("segments"):
        return {
            "": [
                {"at": s["voice_at"], "length": s["voice"], "file": s["file"]}
                for s in data["segments"]
            ]
        }
    return {}


def problems(data: dict, breath: float | None = None, sound_of=None) -> list[str]:
    """Every overlap (and, with `breath`, every pause shorter than it) of a plan."""
    sound_of = sound_of or (
        lambda take: sound(str(take["file"]), float(take["length"]))
    )
    found = []
    for language, takes in placed_takes(data).items():
        timed = []
        for take in sorted(takes, key=lambda t: t["at"]):
            first, last = sound_of(take)
            timed.append(
                (Path(str(take["file"])).stem, take["at"] + first, take["at"] + last)
            )
        for (a, _, a_end), (b, b_start, _) in zip(timed, timed[1:], strict=False):
            gap = b_start - a_end
            where = f"{language}: " if language else ""
            if gap < 0:
                found.append(
                    f"{where}{b} starts at {b_start:.2f} s, while {a} is still "
                    f"heard until {a_end:.2f} s"
                )
            elif breath is not None and gap < breath - 1e-6:
                found.append(
                    f"{where}{a} to {b}: a {gap:.2f} s pause, under the declared "
                    f"breath of {breath:g} s"
                )
    return found


def refuse(data: dict, breath: float | None = None, sound_of=None) -> None:
    found = problems(data, breath, sound_of)
    if found:
        raise Refused(
            "takes overlap in the plan:\n" + "\n".join(f"  {p}" for p in found)
        )
