"""A line bought one sentence at a time, then joined with a breath (UR83).

    "by_sentence": ["chapter-2"],   # in the narration script
    "breath": 0.35                  # seconds of silence between sentences (the default)

A take read as one block runs its sentences together, so a sentence cannot be retaken,
directed or paced alone. A line the script names in `by_sentence` is bought as one take
per sentence, `<line>.s<k>.mp3`, each with the line's voice, delivery and direction,
and `join` makes the line's own take from them: the sentences in order with `breath`
seconds of silence between, and their word times merged at the offsets the join put
them, bound to the joined file. Every pipeline reads the joined take as it reads any
line, and a cut falls on any sentence by its words.

`urdido prepare` buys the sentence takes, transcribes each and joins them; the join is
recorded beside the line's take (`<line>.mp3.join.json`, each part's sha256 and the
breath), so the line is current only while every sentence take is and the join is of
them. `--retake chapter-2.s3 --retake-reason ...` buys that one sentence again and joins
the line anew; `--retake chapter-2` buys every sentence of it again.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

BREATH = 0.35
_PART = re.compile(r"^(?P<line>.+)\.s(?P<n>\d+)$")


def by_sentence(script: dict, name: str) -> bool:
    return name in (script.get("by_sentence") or [])


def line_of(key: str) -> str:
    """The line a sentence take belongs to (`chapter-2.s3` is `chapter-2`)."""
    found = _PART.match(key)
    return found.group("line") if found else key


def units(script: dict, name: str, text: str) -> list[tuple[str, str]]:
    """The takes a line is bought as: itself, or one per sentence where `by_sentence`
    names it, keyed `<line>.s<k>` from 1."""
    if not by_sentence(script, name):
        return [(name, text)]
    from urdido.captions import sentences

    return [(f"{name}.s{k}", s) for k, s in enumerate(sentences(text), 1)]


def part_index(key: str) -> int | None:
    """The sentence number of a sentence take's key (`chapter-2.s3` is 3), else None."""
    found = _PART.match(key)
    return int(found.group("n")) if found else None


def expand(script: dict, names, lines: dict, language: str) -> list[str]:
    """Take names as bought: a `by_sentence` line stands for each of its sentences,
    and a sentence key is kept as it is."""
    out = []
    for name in names:
        line = line_of(name)
        if name == line and by_sentence(script, line) and line in lines:
            out += [key for key, _ in units(script, line, lines[line][language])]
        else:
            out.append(name)
    return list(dict.fromkeys(out))


def record_of(out) -> Path:
    return Path(str(out) + ".join.json")


def _record(parts: list[Path], breath: float) -> dict:
    from urdido.cache import file_hash

    return {
        "parts": [{"take": p.stem, "sha256": file_hash(p)} for p in parts],
        "breath": breath,
    }


def remember(out, parts: list[Path], breath: float) -> Path:
    """Record that `out` is the join of these parts at this breath."""
    from urdido.cache import file_hash

    record = record_of(out)
    record.write_text(
        json.dumps({**_record(parts, breath), "sha256": file_hash(out)}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return record


def joined(out, parts: list[Path], breath: float) -> bool:
    """Whether `out` is the join of these parts, at this breath, and unchanged since."""
    from urdido.cache import file_hash

    out = Path(out)
    try:
        kept = json.loads(record_of(out).read_text("utf-8"))
    except (OSError, ValueError):
        return False
    if not out.is_file() or not all(p.is_file() for p in parts):
        return False
    return kept.get("sha256") == file_hash(out) and {
        k: kept.get(k) for k in ("parts", "breath")
    } == _record(parts, breath)


def _seconds(file: Path) -> float:
    from urdido import media

    return media.seconds(str(file))


def join(parts: list[Path], out: Path, breath: float = BREATH) -> Path:
    """The line's take from its sentence takes, `breath` seconds apart, with their
    word times merged where all of them are current."""
    from urdido.cache import file_hash

    if not parts:
        raise ValueError("join: a line has at least one sentence")
    inputs, chain = [], []
    for n, part in enumerate(parts):
        inputs += ["-i", str(part)]
        chain.append(f"[{n}:a]aresample=44100,aformat=channel_layouts=mono[a{n}]")
    pieces = []
    for n in range(len(parts)):
        pieces.append(f"[a{n}]")
        if n + 1 < len(parts):
            chain.append(f"aevalsrc=0:d={breath:g}:s=44100:c=mono[gap{n}]")
            pieces.append(f"[gap{n}]")
    chain.append(f"{''.join(pieces)}concat=n={len(pieces)}:v=0:a=1[out]")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(chain),
            "-map",
            "[out]",
            "-c:a",
            "libmp3lame",
            "-q:a",
            "2",
            str(out),
        ],
        stdin=subprocess.DEVNULL,
        check=True,
    )
    words, offset, whole = [], 0.0, True
    for part in parts:
        record = part.with_suffix(".words.json")
        try:
            heard = json.loads(record.read_text(encoding="utf-8-sig"))
            whole = whole and heard.get("sha256") == file_hash(part)
        except (OSError, ValueError):
            heard, whole = {"words": []}, False
        words += [
            {
                **w,
                "start": round(w["start"] + offset, 3),
                "end": round(w["end"] + offset, 3),
            }
            for w in heard.get("words", [])
        ]
        offset += _seconds(part) + breath
    remember(out, parts, breath)
    if whole:
        out.with_suffix(".words.json").write_text(
            json.dumps(
                {"sha256": file_hash(out), "service": "joined", "words": words},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    return out
