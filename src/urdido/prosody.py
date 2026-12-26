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
its own bounds once `ENOUGH` sentences are approved, and a recording of the person a
voice was cloned from gives them before that (`reference`, UR141). `max_pause` and
`max_inner` bound the silences inside a take, in seconds. It does not replace the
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


#: UR122: with the prosody extra (numpy), the pitch is read at 16 kHz from 40 ms frames
#: every 10 ms, mean removed, as a closing fall needs; without it the 8 kHz track stays.
FINE_RATE = 16000
HOP = 0.01
_warned = False


def fine_samples(file: str):
    """The take at `FINE_RATE` as a numpy array, or None without the prosody extra."""
    import importlib.util

    if importlib.util.find_spec("numpy") is None:
        global _warned
        if not _warned:
            import sys

            print(
                "prosody: the pitch is read at 8 kHz; pip install urdido[prosody] "
                "reads it at 16 kHz every 10 ms",
                file=sys.stderr,
            )
            _warned = True
        return None
    import numpy

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", file, "-ac", "1", "-ar", str(FINE_RATE)]
        + ["-f", "s16le", "-"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=True,
    ).stdout
    return numpy.frombuffer(raw[: len(raw) // 2 * 2], dtype="<i2").astype("float64")


def fine_track(pcm, start: float, end: float) -> list[tuple[float, float]]:
    """Voiced pitch frames between two seconds from a `fine_samples` array: 40 ms
    frames every `HOP`, mean removed, autocorrelation from 80 to 400 Hz."""
    import numpy

    size, hop = int(FRAME * FINE_RATE), int(HOP * FINE_RATE)
    low, high = int(FINE_RATE / HIGH), int(FINE_RATE / LOW)
    out = []
    for at in range(int(start * FINE_RATE), int(end * FINE_RATE) - size, hop):
        frame = pcm[at : at + size]
        if len(frame) < size or float(numpy.mean(frame * frame)) < 100**2:
            continue
        frame = frame - frame.mean()
        energy = float(numpy.dot(frame, frame))
        lags = numpy.correlate(frame, frame, "full")[size - 1 + low : size + high]
        best = int(numpy.argmax(lags))
        if energy <= 0 or lags[best] / energy < 0.3:
            continue
        out.append((at / FINE_RATE, FINE_RATE / (low + best)))
    return out


def semitones(a: float, b: float) -> float:
    return 12 * math.log2(b / a)


def syllables(text: str) -> int:
    return max(1, len(_VOWELS.findall(text)))


#: UR95: a whole last word lasts at least this many seconds a syllable; Jogarei's cut
#: ones ("noventa" said as "no") lasted 0.02 to 0.05, its whole ones 0.10 or more.
PACE = 0.08
#: The last stretch of voice whose pitch is held against the sentence's (UR95).
CLOSE = 0.3
#: A voice whose approved statements close this far down or more falls as a rule, and
#: is held to a share of its own fall (Tuki closes a median 6.1 down; -2.5 is level).
FALLS, SHARE = -3.0, 0.4
#: Where the voice stops: the last sample above this, in 16-bit units.
FLOOR = 330
#: The fewest voiced frames a close is measured from (UR122): fewer say nothing, where
#: one or two frames read as a close of exactly 0 semitones.
CLOSING_FRAMES = 3


def voice_end(pcm, start: float, until: float) -> float | None:
    """The second the voice last rises above `FLOOR` between two seconds."""
    first, last = int(start * RATE), min(len(pcm), int(until * RATE))
    for i in range(last - 1, first, -1):
        if abs(pcm[i]) >= FLOOR:
            return (i + 1) / RATE
    return None


def spoken_number(word: str) -> bool:
    from urdido.heard import HUNDREDS, JOINS, TENS, UNITS, plain

    return plain(word) in {*UNITS, *TENS, *HUNDREDS, *JOINS, "mil", "thousand"}


def last_syllables(sentence: str, heard_last: str) -> int | None:
    """The syllables of the written sentence's last word, or of its spoken number where
    the transcript wrote one in digits ("90" for "noventa", "25" for "vinte e cinco");
    None where the script itself writes digits, which say nothing of how it sounds."""
    written = [w for w in re.split(r"\s+", sentence.strip()) if re.search(r"\w", w)]
    if not written:
        return None
    if re.search(r"\d", written[-1]):
        return None
    run = 1
    if re.search(r"\d", heard_last):
        while run < len(written) and spoken_number(written[-1 - run]):
            run += 1
        while run > 1 and written[-run].casefold() in {"e", "and"}:
            run -= 1
    return sum(syllables(w) for w in written[-run:])


def pace(pcm, sentence: str, words: list[dict], until: float) -> float | None:
    """UR95: seconds a syllable of the sentence's last word, from its start to where the
    voice stops (a transcriber closes a word it writes in digits early)."""
    last = words[-1]
    count = last_syllables(sentence, last["text"])
    if count is None:
        return None
    stops = voice_end(pcm, last["start"], until)
    end = stops if stops and stops > last["start"] else last["end"]
    return round((end - last["start"]) / count, 3)


def fall(voiced: list[tuple[float, float]], stops: float | None = None) -> float | None:
    """UR95: the pitch of the last `CLOSE` seconds of voice against the sentence's
    median, in semitones (negative falls). UR122: those seconds end where the voice
    stops (`stops`, from the samples), not where the last word's time ends; None where
    too little is voiced, overall or in the close."""
    if len(voiced) < 5:
        return None
    close_at = voiced[-1][0] if stops is None else stops
    hz = sorted(f for _, f in voiced)
    tail = sorted(f for t, f in voiced if close_at - CLOSE <= t <= close_at)
    if len(tail) < CLOSING_FRAMES:
        return None
    return round(semitones(hz[len(hz) // 2], tail[len(tail) // 2]), 2)


def free_close(sentence: str) -> bool:
    """A sentence whose close is not held to a fall: a question rises by design, and an
    exclamation may close level or up (the owner's ruling, UR122)."""
    return sentence.rstrip().endswith(("?", "!"))


def measure(
    pcm, words: list[dict], sentence: str = "", until=None, pitched=True, fine=None
):
    """A sentence's range, rate, ending and closing fall, from its words' span of the
    take, and its last word's pace (UR95). `pitched=False` measures the pace alone,
    which needs no pitch track; `fine`, the take's `fine_samples`, reads the pitch
    from them (UR122)."""
    start, end = words[0]["start"], words[-1]["end"]
    until = until or end + 0.5
    out = {"pace": pace(pcm, sentence, words, until)}
    if not pitched:
        return out
    # UR122: the voice runs past its last word's time; the close is read where it stops.
    stops = voice_end(pcm, words[-1]["start"], until)
    close_at = stops if stops and stops > end else end
    voiced = (
        fine_track(fine, start, close_at)
        if fine is not None
        else track(pcm, start, close_at)
    )
    hz = sorted(f for _, f in voiced)
    spread = (
        semitones(hz[int(len(hz) * 0.1)], hz[int(len(hz) * 0.9) - 1])
        if len(hz) >= 5
        else 0.0
    )
    tail = [f for t, f in voiced if t >= close_at - END]
    movement = semitones(tail[0], tail[-1]) if len(tail) >= 2 else 0.0
    seconds = max(end - start, 1e-3)
    count = sum(syllables(w["text"]) for w in words)
    return {
        "range": round(spread, 2),
        "rate": round(count / seconds, 2),
        "end": round(movement, 2),
        "fall": fall(voiced, close_at),
        **out,
    }


def cut(measured: dict, rules: dict) -> str | None:
    """UR95: why a sentence's last word reads as cut short, or None."""
    least = rules.get("min_pace", PACE)
    if measured.get("pace") is not None and measured["pace"] < least:
        return (
            f"its last word lasts {measured['pace']:g} s a syllable, under {least:g}: "
            "it is cut short"
        )
    return None


#: UR141: a silence this long or more is a pause; shorter ones are a consonant closing.
PAUSE = 0.12
#: A pause's frame, and the share of the take's loud frames it stays under.
QUIET_FRAME, QUIET = 0.01, 0.05
#: How much further than the nearest gap, in seconds, a mark still takes a pause.
NEAR = 0.3
_MARK = re.compile(r"[.,;:!?…—–-][\"'”’)]*$")


def silences(pcm) -> list[tuple[float, float]]:
    """The silent stretches between the first and the last sound of a take."""
    step = int(QUIET_FRAME * RATE)
    levels = [
        math.sqrt(sum(s * s for s in pcm[at : at + step]) / step)
        for at in range(0, len(pcm) - step + 1, step)
    ]
    if not levels:
        return []
    floor = sorted(levels)[int(len(levels) * 0.9)] * QUIET
    loud = [i for i, level in enumerate(levels) if level > floor]
    return [
        ((a + 1) * QUIET_FRAME, b * QUIET_FRAME)
        for a, b in zip(loud, loud[1:], strict=False)
        if (b - a - 1) * QUIET_FRAME >= PAUSE - 1e-9
    ]


def marks(line: str, words: list[dict]) -> list[bool | None]:
    """Per heard word, whether the script writes a mark after it (a comma, a full stop,
    a dash); None where the word heard is not the script's."""
    import difflib

    from urdido.heard import TAG, plain

    written = TAG.sub(" ", line).split()
    tokens: list[list] = []
    for piece in written:
        if plain(piece):
            tokens.append([plain(piece), bool(_MARK.search(piece))])
        elif tokens:  # a dash standing alone belongs to the word before it
            tokens[-1][1] = True
    out: list[bool | None] = [None] * len(words)
    same = difflib.SequenceMatcher(
        a=[t for t, _ in tokens], b=[plain(w["text"]) for w in words], autojunk=False
    )
    for a, b, size in same.get_matching_blocks():
        for i in range(size):
            out[b + i] = tokens[a + i][1]
    return out


def pauses(line: str, words: list[dict], pcm) -> list[dict]:
    """UR141: each pause inside a take: its second, its length, the word before it and
    whether the script writes a mark there. The length is read from the samples (a
    transcriber stretches a word's time over the silence beside it) and the pause falls
    between the two words nearest it, or at a mark within `NEAR`: a short word after a
    full stop ("E") is often timed from the silence before it."""
    marked = marks(line, words)
    out = []
    for start, end in silences(pcm):

        def away(i, start=start, end=end):
            return max(words[i]["end"] - end, start - words[i + 1]["start"], 0.0)

        between = range(len(words) - 1)
        if not between:
            break
        i = min(between, key=away)
        near = [j for j in between if marked[j] and away(j) <= away(i) + NEAR]
        if not marked[i] and near:
            i = min(near, key=away)
        out.append(
            {
                "at": round(start, 2),
                "seconds": round(end - start, 2),
                "after": words[i]["text"],
                "mark": marked[i],
            }
        )
    return out


def paused(line: str, words: list[dict], pcm, rules: dict) -> list[dict]:
    """UR141: the pauses longer than `max_pause`, and those over `max_inner` where the
    script writes no mark."""
    out = []
    for row in pauses(line, words, pcm):
        said = f'a {row["seconds"]:g} s pause after "{row["after"]}"'
        if row["mark"] is False and row["seconds"] > rules.get("max_inner", math.inf):
            why = f"{said}, where the script writes no mark: the phrase is split"
        elif row["seconds"] > rules.get("max_pause", math.inf):
            why = f"{said}, over {rules['max_pause']:g}: it is too long"
        else:
            continue
        out.append({"sentence": line, **row, "why": why})
    return out


def findings(sentence: str, measured: dict, rules: dict) -> list[str]:
    found = []
    closes = measured.get("fall")
    if (
        "max_fall" in rules
        and closes is not None
        and not free_close(sentence)
        and closes > rules["max_fall"]
    ):
        found.append(
            f"it closes {closes:g} semitones from its median, where this voice falls "
            f"under {rules['max_fall']:g}: it stops level"
        )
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
    if (
        sentence.rstrip().endswith("?")
        and measured["end"] < 0
        and not rules.get("questions_fall")
    ):
        found.append(f"a question ending {measured['end']:g} semitones down")
    return found


def each(line: str, words: list[dict], file: str, pcm=None, pitched=True) -> list[dict]:
    """Every sentence of a take with its second and its measures."""
    from urdido.captions import sentence_ends, sentences

    spoken = sentences(line)
    if not spoken or not words:
        return []
    pcm = samples(file) if pcm is None else pcm
    fine = None
    if pitched and Path(file).is_file():
        try:
            fine = fine_samples(file)
        except (OSError, subprocess.CalledProcessError):
            fine = None  # a take ffmpeg cannot read at 16 kHz keeps the 8 kHz track
    ends = sentence_ends(spoken, words, words[-1]["end"])
    out, first = [], 0
    for sentence, last in zip(spoken, ends, strict=False):
        own = words[first : last + 1]
        first = last + 1
        if own:
            # The voice may run past the word's time, but never into the next sentence.
            until = words[first]["start"] if first < len(words) else len(pcm) / RATE
            out.append(
                {
                    "sentence": sentence,
                    "at": own[0]["start"],
                    **measure(pcm, own, sentence, until, pitched, fine),
                }
            )
    return out


def check(
    line: str, words: list[dict], file: str, rules: dict, pcm=None, rows=None
) -> list[dict]:
    """Each sentence of a take that misses the prosody's bounds, with why. A last word
    cut short is always measured, and is `cut` (UR95); the rest only where `rules`
    bound them, since a pitch track is slow. `rows` are the take's `each`, where they
    are already measured."""
    pitched = any(key in rules for key in ("min_range", "max_rate", "max_fall"))
    held = any(key in rules for key in ("max_pause", "max_inner"))
    if pcm is None and (rows is None or held):
        pcm = samples(file)
    out = paused(line, words, pcm, rules) if held and words else []
    for row in each(line, words, file, pcm, pitched) if rows is None else rows:
        short = cut(row, rules)
        if short:
            out.append({**row, "why": short, "cut": True})
        if pitched:
            out += [
                {**row, "why": why} for why in findings(row["sentence"], row, rules)
            ]
    return out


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
    learned = {
        "min_range": min(row["range"] for row in heard),
        "max_rate": max(row["rate"] for row in heard),
        "sentences": len(heard),
    }
    # UR95: a voice that closes its statements falling is held to a share of its fall.
    falls = sorted(
        row["fall"]
        for row in heard
        if row.get("fall") is not None and not free_close(row["sentence"])
    )
    if len(falls) >= ENOUGH and falls[len(falls) // 2] <= FALLS:
        learned["max_fall"] = round(falls[len(falls) // 2] * SHARE, 2)
    return learned


def rules(
    declared: dict | None, learned: dict | None, recorded: dict | None = None
) -> dict:
    """The bounds a take is held to: the voice's profile where it has one, each bound
    falling back to the person's recording (`reference.bounds`, UR141), then to the
    script's `prosody`."""
    out = {**(declared or {}), **(recorded or {})}
    out.pop("sentences", None)
    for key in ("min_range", "max_rate", "max_fall"):
        if learned and key in learned:
            out[key] = learned[key]
    return out
