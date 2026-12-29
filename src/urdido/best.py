"""The best of several takes of a line, scored, with a ledger beside it (UR90).

    "best_of": 3        # in the narration script: up to three takes of each line

A take is kept as soon as one is bought, and a wrong one was found only by buying it
again by hand. With `best_of`, `urdido prepare --execute` scores each take it buys with
the checks it already has, and while the take is not clean (and the ceiling allows)
buys it again, up to `best_of` takes, each under a seed no take of the line was read
with (UR146). It stops early where a take's only fault is words the take before it was
heard wrong in too: that is the transcriber's spelling, which no other take changes. It
stops as well where the line's last three takes, this run's or an earlier one's, were
refused for the same name and nothing else (UR159): the script's spelling of the name is
what to change, and an explicit retake still buys one.
The best scored is moved into place; the others
stay beside it as `<key>.retake-<time>.mp3`, as a retake leaves them. A score is, in
order of weight: words the hearing refuses, a last word cut short (UR95), words heard
differently, then prosody findings. Where the voice has a `reference` (UR141), a tie
goes to the take whose sentences' median range is nearest the recording's; any other tie
keeps the take already in place.

A line not bought in a run whose take in place is refused is judged again against the
takes on disk, by the script as it is now (UR156): a `lexicon` entry written since can
let one of them pass, with nothing bought.

`<key>.takes.json` beside the take is the ledger: the text, the direction, each take's
seed (where its record has one) and scores, which was kept and why. A line whose text
is unchanged is not bought again, so its ledger stands.
"""

from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

from urdido import heard, prosody

#: What a score counts, heaviest first.
WEIGHTS = ("refused", "cut", "differs", "prosody")


def score(text: str, words: list[dict], file: str, script: dict, language: str, bounds):
    """A take's faults against its line."""
    said = heard.compare(
        text,
        words,
        (script.get("pronounce") or {}).get(language, {}),
        script.get("lexicon"),
        heard.level(script, language),
    )
    rows = None
    try:
        if "range" in bounds:
            rows = prosody.each(text, words, file)
        sounded = prosody.check(text, words, file, bounds, rows=rows)
    except (OSError, subprocess.CalledProcessError):
        sounded = []
    away = (
        {"away": round(abs(median(r["range"] for r in rows) - bounds["range"]), 2)}
        if rows
        else {}
    )
    return {
        "refused": len(said.get("refused") or []),
        "cut": sum(1 for row in sounded if row.get("cut")),
        "differs": len(said.get("missing") or []) + len(said.get("added") or []),
        "prosody": sum(1 for row in sounded if not row.get("cut")),
        **away,
        "found": {
            "refused": [r["word"] for r in said.get("refused") or []],
            "refused_at": [r["at"] for r in said.get("refused") or []],
            "missing": [[r["word"], r["at"]] for r in said.get("missing") or []],
            "added": [[r["word"], r["at"]] for r in said.get("added") or []],
            "prosody": [row.get("why", "") for row in sounded],
        },
    }


def trimmed(word: str) -> str:
    return word.strip(" .,!?;:\"'()…")


def bare(word: str) -> str:
    return trimmed(word).casefold()


def instead(
    audio: Path, text: str, script: dict, language: str, into: dict | None = None
) -> dict:
    """What was heard where the line's refused names should be, over every take of it on
    disk (UR157): `{name: {"takes": 4, "heard": {"miozião": 3, "Museum": 1}}}`, a name
    by its folded spelling and `takes` every take heard, the ones that pass too. `into`
    adds to an earlier answer, for a line bought sentence by sentence."""
    from urdido import keywords
    from urdido.sources.model import RecordingRefused

    told, lost = {} if into is None else into, []
    for file in candidates(audio):
        try:
            words = keywords.word_record(file)
        except (RecordingRefused, ValueError, KeyError, OSError):
            continue
        lost.append(
            heard.compare(
                text,
                words,
                (script.get("pronounce") or {}).get(language, {}),
                script.get("lexicon"),
                heard.level(script, language),
            )["refused"]
        )
    for name in {bare(row["word"]) for rows in lost for row in rows}:
        entry = told.setdefault(name, {"takes": 0, "heard": {}})
        entry["takes"] += len(lost)
        for rows in lost:
            for row in rows:
                if bare(row["word"]) != name:
                    continue
                form = trimmed(row["heard"])
                known = next((f for f in entry["heard"] if bare(f) == bare(form)), form)
                entry["heard"][known] = entry["heard"].get(known, 0) + 1
    for entry in told.values():
        entry["heard"] = dict(sorted(entry["heard"].items(), key=lambda kv: -kv[1]))
    return told


def door(name: str, entry: dict, script: dict) -> str | None:
    """Which part of the script a refused name points at (UR157), for a person to
    confirm by ear: one form in every take is how the transcriber spells it (`lexicon`),
    forms that vary are the voice's (`pronounce`). None where one take says nothing."""
    forms = entry["heard"]
    if sum(forms.values()) < 2:
        return None
    wrong = {
        bare(form)
        for word, row in (script.get("lexicon") or {}).items()
        if bare(word) == bare(name)
        for form in row.get("refused") or []
    }
    if len(forms) > 1 or "nothing" in forms or wrong & {bare(f) for f in forms}:
        return "pronounce"
    return "lexicon"


#: What each door asks of the person who listens.
DOORS = {
    "pronounce": "the voice says it wrong: listen, then respell it in pronounce",
    "lexicon": "it is always written the same way: listen, and if the voice says it "
    "right add that form to the name's `also` in lexicon",
}


def told(name: str, entry: dict, script: dict) -> str:
    """One refused name as a printed line says it."""
    forms = ", ".join(
        f'"{form}" {n}' if form != "nothing" else f"nothing {n}"
        for form, n in entry["heard"].items()
    )
    takes = f"{entry['takes']} take{'s' if entry['takes'] != 1 else ''}"
    way = door(name, entry, script)
    return f'"{trimmed(name)}" not heard: {forms}, in {takes}' + (
        f"; {DOORS[way]}" if way else ""
    )


#: How long after a word the line lost its replacement may start, in seconds.
INSTEAD = 1.5


def repeated(now: dict, before: dict | None) -> bool:
    """Whether a take's only fault is words the take before it lost too (UR146)."""
    if not before or any(now[key] for key in ("refused", "cut", "prosody")):
        return False
    found, last = now.get("found"), before.get("found")
    if not found or not last or not found["missing"]:
        return False
    if not {w for w, _ in found["missing"]} <= {w for w, _ in last["missing"]}:
        return False
    # a word added where nothing is missing was said, not misspelled
    return all(
        any(0 <= at - lost <= INSTEAD for _, lost in found["missing"])
        for _, at in found["added"]
    )


#: Takes in a row refused for the same names before buying stops (UR159).
LOST = 3


def lost_names(history: list[dict]) -> list[str]:
    """The names every one of the last takes was refused for, where nothing else is
    wrong with them (UR159): a name the script spells badly fails under every seed,
    while a cut end or a flat close is another take's to mend. Empty where a seed may
    still help."""
    last = history[-LOST:]
    if len(last) < LOST:
        return []
    names = [{bare(word) for word in take["found"]["refused"]} for take in last]
    if not names[0] or any(other != names[0] for other in names):
        return []
    for take in last:
        found = take["found"]
        if take["cut"] or take["prosody"] or found["missing"]:
            return []
        # what was heard in the name's place is counted as added; any other word is not
        if not all(
            any(0 <= at - lost <= INSTEAD for lost in found.get("refused_at") or [])
            for _, at in found["added"]
        ):
            return []
    return [trimmed(word) for word in dict.fromkeys(last[-1]["found"]["refused"])]


def in_order(audio: Path) -> list[Path]:
    """The line's takes on disk as they were read, the oldest first."""
    return sorted(
        candidates(audio),
        key=lambda f: (record(f).get("produced_at") or "", f.stat().st_mtime_ns),
    )


def next_seed(audio: Path, declared: int) -> int:
    """The seed after every one this line was read with (UR146): the take in place is
    the best scored, not the last read, so the seed after its own may be used."""
    read = [
        (record(f).get("details") or {}).get("take", {}).get("seed")
        for f in candidates(audio)
    ]
    return max([s for s in read if type(s) is int] or [declared]) + 1


def rank(scores: dict) -> tuple:
    return (*(scores[key] for key in WEIGHTS), scores.get("away", 0))


def clean(scores: dict) -> bool:
    return not any(scores[key] for key in WEIGHTS)


def record(file: Path) -> dict:
    try:
        return json.loads(Path(str(file) + ".prov.json").read_text("utf-8-sig"))
    except (OSError, ValueError):
        return {}


def _read_as(file: Path) -> tuple:
    """What a take was read from: the text, the voice, the model and the delivery, never
    the seed."""
    kept = record(file)
    details = kept.get("details") or {}
    return (
        kept.get("prompt"),
        details.get("voice"),
        (kept.get("engine") or {}).get("model"),
        (details.get("take") or {}).get("instruct"),
        details.get("delivery"),
    )


def candidates(audio: Path) -> list[Path]:
    """The take in place and those set aside beside it that read the same prompt in the
    same voice, model and delivery: a take of another voice (the line's speaker changed
    since) never competes, or a better-scored take of the old speaker comes back
    (UR140)."""
    same = _read_as(audio)
    aside = sorted(audio.parent.glob(f"{audio.stem}.retake-*{audio.suffix}"))
    return [audio, *(f for f in aside if _read_as(f) == same)]


def cleared(audio: Path, file: Path, scores: dict) -> list[str]:
    """The words the line's ledger has a take refused for that it no longer is: what a
    change of the script let pass (UR156)."""
    try:
        rows = json.loads(
            audio.with_name(f"{audio.stem}.takes.json").read_text("utf-8")
        )["takes"]
        was = next(row["scores"] for row in rows if row["file"] == file.name)
        before = was["found"]["refused"]
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return []
    return sorted(set(before) - set(scores["found"]["refused"]))


def _moves(file: Path, to: Path) -> list[tuple[Path, Path]]:
    pairs = [(file, to), (Path(str(file) + ".prov.json"), Path(str(to) + ".prov.json"))]
    pairs.append((file.with_suffix(".words.json"), to.with_suffix(".words.json")))
    return [(a, b) for a, b in pairs if a.exists()]


def put_in_place(best: Path, audio: Path) -> Path | None:
    """Move `best` (with its record and word times) into `audio`'s place, setting the
    take there aside as a retake; the name it was set aside under, or None."""
    if best == audio:
        return None
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%f")
    aside = audio.with_name(f"{audio.stem}.retake-{stamp}{audio.suffix}")
    for a, b in _moves(audio, aside):
        os.replace(a, b)
    for a, b in _moves(best, audio):
        os.replace(a, b)
    return aside


def ledger(
    audio: Path, text: str, direction, scored: list[tuple[Path, dict]], kept: Path
):
    """Write `<key>.takes.json`: every take's scores and why the kept one won."""
    best = dict(scored)[kept]
    why = (
        "every check passed"
        if clean(best)
        else "the fewest faults: "
        + ", ".join(f"{k} {best[k]}" for k in WEIGHTS if best[k])
    )
    rows = [
        {
            "file": file.name,
            "seed": (record(file).get("details") or {}).get("seed"),
            "scores": scores,
            "kept": file == kept,
        }
        for file, scores in scored
    ]
    file = audio.with_name(f"{audio.stem}.takes.json")
    file.write_text(
        json.dumps(
            {"text": text, "direction": direction, "takes": rows, "why": why},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return file
