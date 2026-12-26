"""A cloned voice held to the recording of the person it was cloned from (UR141).

    "speakers": {"host": {"voice": "ab12", "reference": "voices/host.flac"}}

`reference` (the script's, or a speaker's own) is a recording of the person, a path from
the declaration, with the words they say beside it as `<name>.txt`. It is heard once by
the provider's local transcriber and its measures are kept in the provider's work folder
under the recording's hash. What they bound:

- `min_range`: `NARROWEST` of the narrowest sentence of the recording;
- `max_rate`: its fastest sentence with `FASTER`;
- `max_pause`: its longest pause at a mark of the text, with `LONGER`, and never under
  `MARKED`;
- `max_inner`: its longest pause where the text writes no mark, with `LONGER`, and never
  under `INNER`;
- `questions_fall`: whether one of its own questions does not rise, so a take's may
  fall too.

`range`, the recording's median, bounds nothing: `best_of` reads it to choose between
takes with the same faults.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from statistics import median

from urdido import heard, prosody, providers
from urdido.cache import file_hash
from urdido.errors import Refused

#: The margins between one short recording and all a voice may do. They are chosen from
#: a podcast take the owner approved, which read a sentence at 0.67 of the recording's
#: narrowest and one at 1.24 of its fastest (UR143).
NARROWEST, FASTER, LONGER = 0.65, 1.25, 1.25
#: The least a pause without a mark is held to, in seconds.
INNER = 0.35
#: The least a pause at a mark is held to (UR142): a recording read without a stop does
#: not say the person never pauses, and Jogarei's Tuki was given a bound of 0.16 s.
MARKED = 0.6
#: The fewest sentences a recording gives bounds from.
SENTENCES = 3
#: The fewest syllables of a sentence its rate is read from.
SYLLABLES = 12
#: The share of the text's words the hearing must find, or the text is another one.
SAID = 0.7
#: Changes when what is measured does, so a kept measure is made again.
VERSION = 5


def learned(rows: list[dict], pauses: list[dict]) -> dict:
    """The bounds a recording's sentences and pauses give."""
    ranges = [row["range"] for row in rows]
    # A greeting of two words is timed too coarsely to say how fast a person speaks.
    whole = [r["rate"] for r in rows if prosody.syllables(r["sentence"]) >= SYLLABLES]
    rates = whole or [row["rate"] for row in rows]
    out = {
        "min_range": round(min(ranges) * NARROWEST, 2),
        "max_rate": round(max(rates) * FASTER, 2),
        "range": round(median(ranges), 2),
        "sentences": len(rows),
    }
    marked = [p["seconds"] for p in pauses if p["mark"]]
    inside = [p["seconds"] for p in pauses if p["mark"] is False]
    if marked:
        out["max_pause"] = round(max(MARKED, max(marked) * LONGER), 2)
    out["max_inner"] = round(max([INNER, *(s * LONGER for s in inside)]), 2)
    asked = [row["end"] for row in rows if row["sentence"].rstrip().endswith("?")]
    if asked and min(asked) <= 0:
        out["questions_fall"] = True
    return out


def bounds(root, recording) -> dict:
    """The bounds of a recording, measured once and kept under its hash."""
    recording = Path(recording)
    script = recording.with_suffix(".txt")
    for file in (recording, script):
        if not file.is_file():
            raise Refused(
                f"the voice's reference needs {file}: the person's recording, and the "
                "words they say in it as a .txt of the same name"
            )
    text = " ".join(script.read_text("utf-8-sig").split())
    folder = providers.work_dir(root, "urdido", "references")
    name = file_hash(recording)
    kept = folder / f"{name}.json"
    try:
        before = json.loads(kept.read_text("utf-8"))
        if before["version"] == VERSION and before["text"] == text:
            return before["bounds"]
    except (OSError, ValueError, KeyError):
        pass
    folder.mkdir(parents=True, exist_ok=True)
    # Heard from a copy: the transcriber writes its record beside what it hears.
    copy = folder / f"{name}{recording.suffix}"
    shutil.copyfile(recording, copy)
    words = providers.heard(
        root, copy.resolve().relative_to(Path(root).resolve()).as_posix(), text
    )
    said = {heard.plain(w["text"]) for w in words}
    asked = [heard.plain(t) for t in heard.tokens(text)]
    if sum(t in said for t in asked) < SAID * len(asked):
        raise Refused(
            f"{script} is not what {recording.name} says: heard "
            f'"{" ".join(w["text"] for w in words)[:120]}"'
        )
    pcm = prosody.samples(str(recording))
    rows = prosody.each(text, words, str(recording), pcm)
    if len(rows) < SENTENCES:
        raise Refused(
            f"{recording.name} says {len(rows)} sentence(s); a voice's reference needs "
            f"{SENTENCES} or more"
        )
    found = learned(rows, prosody.pauses(text, words, pcm))
    kept.write_text(
        json.dumps(
            {
                "version": VERSION,
                "recording": recording.name,
                "text": text,
                "bounds": found,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return found
