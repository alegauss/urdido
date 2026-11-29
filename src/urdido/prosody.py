"""How a take sounds, measured per sentence before a person listens (UR89).

    "prosody": {"min_range": 3.0, "max_rate": 7.0}   # in the narration script

A read can say every word right and still sound flat or rushed, and a question can end
falling. Each sentence of a take is measured from its own samples and word times:

- its pitch range, in semitones between the 10th and the 90th percentile of the
  voiced frames' pitch (autocorrelation over 40 ms frames, 80 to 400 Hz);
- its rate, in syllables (vowel groups of its words) per second;
- the movement of its last 0.4 s of voiced pitch.

With `prosody` declared, a sentence whose range is under `min_range` (a monotone read),
whose rate is over `max_rate` (rushed), or that ends in `?` with its pitch falling, is
listed for review with the measure and the bound it missed. The owner's approved takes
(`urdido prepare --approve`, kept in the narration's `approved.json`) give each voice
its own bounds once `ENOUGH` sentences are approved. It does not replace the
owner's ear; a take that would plainly fail it never reaches them.
"""

from __future__ import annotations

import array
import json
import math
import re
import subprocess
from pathlib import Path

RATE = 8000
FRAME = 0.04
LOW, HIGH = 80.0, 400.0
END = 0.4
_VOWELS = re.compile(r"[aeiouyàáâãäåèéêëìíîïòóôõöùúûüý]+", re.IGNORECASE)


def samples(file: str) -> array.array:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            file,
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "s16le",
            "-",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=True,
    ).stdout
    out = array.array("h")
    out.frombytes(raw[: len(raw) // 2 * 2])
    return out


def pitch(frame) -> float | None:
    """A frame's pitch in Hz by autocorrelation, or None where it is unvoiced."""
    n = len(frame)
    energy = sum(s * s for s in frame)
    if n == 0 or energy / n < 100**2:
        return None
    best, lag_of = 0.0, None
    for lag in range(int(RATE / HIGH), int(RATE / LOW) + 1):
        if lag >= n:
            break
        corr = sum(frame[i] * frame[i + lag] for i in range(n - lag))
        if corr > best:
            best, lag_of = corr, lag
    if lag_of is None or best / energy < 0.3:
        return None
    return RATE / lag_of


def track(pcm, start: float, end: float) -> list[tuple[float, float]]:
    """Voiced pitch frames between two seconds: (second, Hz)."""
    step = int(FRAME * RATE)
    out = []
    for at in range(int(start * RATE), int(end * RATE) - step, step):
        hz = pitch(pcm[at : at + step])
        if hz is not None:
            out.append((at / RATE, hz))
    return out


def semitones(a: float, b: float) -> float:
    return 12 * math.log2(b / a)


def syllables(text: str) -> int:
    return max(1, len(_VOWELS.findall(text)))


def measure(pcm, words: list[dict]) -> dict:
    """A sentence's range, rate and ending, from its words' span of the take."""
    start, end = words[0]["start"], words[-1]["end"]
    voiced = track(pcm, start, end)
    hz = sorted(f for _, f in voiced)
    spread = (
        semitones(hz[int(len(hz) * 0.1)], hz[int(len(hz) * 0.9) - 1])
        if len(hz) >= 5
        else 0.0
    )
    tail = [f for t, f in voiced if t >= end - END]
    movement = semitones(tail[0], tail[-1]) if len(tail) >= 2 else 0.0
    seconds = max(end - start, 1e-3)
    count = sum(syllables(w["text"]) for w in words)
    return {
        "range": round(spread, 2),
        "rate": round(count / seconds, 2),
        "end": round(movement, 2),
    }


def findings(sentence: str, measured: dict, rules: dict) -> list[str]:
    found = []
    if "min_range" in rules and measured["range"] < rules["min_range"]:
        found.append(
            f"a {measured['range']:g} semitone range, under "
            f"{rules['min_range']:g}: it reads flat"
        )
    if "max_rate" in rules and measured["rate"] > rules["max_rate"]:
        found.append(
            f"{measured['rate']:g} syllables a second, over "
            f"{rules['max_rate']:g}: it reads rushed"
        )
    if sentence.rstrip().endswith("?") and measured["end"] < 0:
        found.append(f"a question ending {measured['end']:g} semitones down")
    return found


def each(line: str, words: list[dict], file: str, pcm=None) -> list[dict]:
    """Every sentence of a take with its second and its measures."""
    from urdido.captions import sentence_ends, sentences

    spoken = sentences(line)
    if not spoken or not words:
        return []
    pcm = samples(file) if pcm is None else pcm
    ends = sentence_ends(spoken, words, words[-1]["end"])
    out, first = [], 0
    for sentence, last in zip(spoken, ends, strict=False):
        own = words[first : last + 1]
        first = last + 1
        if own:
            out.append(
                {"sentence": sentence, "at": own[0]["start"], **measure(pcm, own)}
            )
    return out


def check(line: str, words: list[dict], file: str, rules: dict, pcm=None) -> list[dict]:
    """Each sentence of a take that misses the prosody's bounds, with why."""
    return [
        {**row, "why": why}
        for row in each(line, words, file, pcm)
        for why in findings(row["sentence"], row, rules)
    ]


# A voice's profile (the rest of UR89): the takes the owner approved, measured.
LEDGER = "approved.json"
ENOUGH = 5


def ledger(folder) -> list[dict]:
    file = Path(folder) / LEDGER
    return json.loads(file.read_text("utf-8")) if file.exists() else []


def approve(folder, entry: dict) -> None:
    """Record an approved take's sentences in the narration's `approved.json`; a take
    approved again replaces its earlier entry."""
    keep = [
        old
        for old in ledger(folder)
        if (old["take"], old["language"]) != (entry["take"], entry["language"])
    ]
    keep.append(entry)
    (Path(folder) / LEDGER).write_text(
        json.dumps(keep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def profile(folder, voice: str) -> dict | None:
    """The ranges a voice's approved sentences fall in: its narrowest range is the
    floor and its fastest rate the ceiling. None until `ENOUGH` sentences are
    approved."""
    heard = [
        row
        for entry in ledger(folder)
        if entry.get("voice") == voice
        for row in entry["sentences"]
    ]
    if len(heard) < ENOUGH:
        return None
    return {
        "min_range": min(row["range"] for row in heard),
        "max_rate": max(row["rate"] for row in heard),
        "sentences": len(heard),
    }


def rules(declared: dict | None, learned: dict | None) -> dict:
    """The bounds a take is held to: the voice's profile where it has one, each bound
    falling back to the script's `prosody`."""
    out = dict(declared or {})
    for key in ("min_range", "max_rate"):
        if learned and key in learned:
            out[key] = learned[key]
    return out
