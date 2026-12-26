"""Why takes were bought again (UR147).

With `best_of`, each take `urdido prepare --execute` reads adds one line to
`urdido/takes.jsonl` in the project's work folder: when, the video and the line, the
take's seed and voice, the seconds it took to read, its scores, what was heard wrong,
and whether it was kept. The log only grows, so it still says why a take was refused
after the line was read again over it.

    urdido takes                 # the last 7 days, summed up
    urdido takes --days 1 --video abertura-plantao
    urdido takes --json          # the same summary for a script

The summary names how many takes passed at once, what refused the others, the words most
often heard wrong and the recordings made twice.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path

from urdido import best, providers


def log(root) -> Path:
    return providers.work_dir(root, "urdido", "takes.jsonl")


def sha(file: Path) -> str:
    return sha256(Path(file).read_bytes()).hexdigest()[:16]


def second_hearing(audio: Path) -> dict | None:
    try:
        record = json.loads(audio.with_suffix(".words.json").read_text("utf-8-sig"))
    except (OSError, ValueError):
        return None
    return record.get("second")


def reading(audio: Path) -> dict:
    """What a take's record says of how it was read, taken before it is moved aside."""
    details = best.record(audio).get("details") or {}
    return {
        "sha": sha(audio),
        "seed": (details.get("take") or {}).get("seed"),
        "voice": details.get("voice"),
        "audio_seconds": details.get("audio_seconds"),
        "read_seconds": details.get("gen_seconds"),
        **({"second": second} if (second := second_hearing(audio)) else {}),
    }


def write(root, *, video, line, language, read, scored, kept):
    """Add one row for each take read. A log not written never stops a take."""
    scores = dict(scored)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    rows = []
    for n, take in enumerate(read, 1):
        faults = dict(scores.get(take["sha"]) or {})
        found = faults.pop("found", None)
        rows.append(
            {
                "at": now,
                "video": video,
                "line": line,
                "language": language,
                "try": n,
                **take,
                "scores": faults or None,
                "found": found,
                "kept": take["sha"] == kept,
            }
        )
    file = log(root)
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("a", encoding="utf-8") as out:
            out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    except OSError as error:
        print(f"prepare: the take log was not written: {error}")


def load(root, days=None, video=None) -> list[dict]:
    file = log(root)
    if not file.is_file():
        return []
    since = datetime.now(UTC) - timedelta(days=days) if days else None
    rows = []
    for text in file.read_text("utf-8").splitlines():
        try:
            row = json.loads(text)
            at = datetime.fromisoformat(row["at"])
        except (ValueError, KeyError, TypeError):
            continue  # a line cut by a stopped run
        if (since is None or at >= since) and (not video or video in str(row["video"])):
            rows.append(row)
    return rows


def bare(word: str) -> str:
    return word.strip(".,!?;:\"'()").casefold()


def why(row: dict) -> str:
    """The faults a take was refused for, `clean`, or `not scored`."""
    if not row.get("scores"):
        return "not scored"
    return " + ".join(k for k in best.WEIGHTS if row["scores"].get(k)) or "clean"


def summary(rows: list[dict]) -> dict:
    lines, seen = defaultdict(int), set()
    twice, wasted = [], 0.0
    lost, sounded, both = Counter(), Counter(), Counter()
    seconds = [row["second"] for row in rows if row.get("second")]
    for row in rows:
        place = (row["video"], row["line"], row["language"])
        lines[place, row["at"]] += 1
        if (place, row["sha"]) in seen:
            twice.append(f"{row['video']} {row['line']} seed {row['seed']}")
            wasted += row.get("read_seconds") or 0
        seen.add((place, row["sha"]))
        found = row.get("found") or {}
        lost.update({bare(w) for w, _ in found.get("missing", [])})
        sounded.update(found.get("prosody", []))
        for word in {bare(w) for w in (row.get("second") or {}).get("both", [])}:
            both[f"{word} ({row['video']} {row['line']} seed {row['seed']})"] += 1
    return {
        "lines": len(lines),
        "takes": len(rows),
        "takes_per_line": round(len(rows) / len(lines), 2) if lines else 0,
        "first_try": sum(1 for n in lines.values() if n == 1),
        "read_minutes": round(sum(r.get("read_seconds") or 0 for r in rows) / 60, 1),
        "why": dict(Counter(map(why, rows)).most_common()),
        "misheard": dict(lost.most_common(15)),
        "both": dict(both.most_common(15)),
        "second_hearings": len(seconds),
        "second_kept": sum(1 for s in seconds if s["kept"]),
        "prosody": dict(sounded.most_common(5)),
        "read_twice": twice,
        "read_twice_minutes": round(wasted / 60, 1),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="urdido takes", description="Say why takes were bought again."
    )
    parser.add_argument("--root", default=".", help="the project's root (default: .)")
    parser.add_argument(
        "--days", type=float, default=7, help="how far back, 0 for all (default: 7)"
    )
    parser.add_argument("--video", help="only videos whose name holds this")
    parser.add_argument("--json", action="store_true", help="the summary as JSON")
    args = parser.parse_args(argv)
    told = summary(load(args.root, args.days, args.video))
    if args.json:
        print(json.dumps(told, ensure_ascii=False, indent=2))
        return 0
    if not told["takes"]:
        print(f"no takes logged in {log(args.root)} for this period")
        return 0
    print(
        f"{told['lines']} lines read in {told['takes']} takes "
        f"({told['takes_per_line']} a line), {told['read_minutes']} min of reading; "
        f"{told['first_try']} lines kept their first take"
    )
    for title, key in (
        ("why", "why"),
        ("words heard wrong", "misheard"),
        ("words both transcribers lost, the ones worth a listen", "both"),
        ("melody and pauses", "prosody"),
    ):
        if told[key]:
            print(f"\n{title}:")
            for name, n in told[key].items():
                print(f"  {n:4}  {name}")
    if told["second_hearings"]:
        print(
            f"\n{told['second_hearings']} takes heard a second time; "
            f"the second heard {told['second_kept']} of them better"
        )
    if told["read_twice"]:
        print(
            f"\nthe same recording made twice ({told['read_twice_minutes']} min): "
            + ", ".join(told["read_twice"])
        )
    return 0
