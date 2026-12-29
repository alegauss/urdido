"""Try spellings of a name before the script declares one (UR158).

    urdido spell video.toml --language pt --name Mewseum --try Miuzíam --try Miuzíum
    urdido spell video.toml --language pt --name Mewseum --try Miuzíam --execute

A name the voice says wrong is respelled in the script's `pronounce`, and a wrong guess
there reads again every line that says the name. This reads each spelling in real
sentences with a few seeds, hears each read with the transcribers `prepare` uses, and
says how many passed and what was heard in the others. The script's own spelling (or the
name as written, where it has none) is read first, so a new one has something to beat.

The sentences are the script's shortest two that say the name, or those given with
`--sentence`. Nothing is read without `--execute`; the first answer is the price. The
clips go to `urdido/spell` in the project's work folder, never beside the takes, and the
script is not touched. A clip already read is kept, so a run stopped halfway goes on.

A pass is what the transcriber wrote, not how it sounds: listen to the clips before
choosing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from urdido import best, heard, keywords, media, providers, runlock
from urdido.errors import Refused, UrdidoError
from urdido.narration import DELIVERY, Takes
from urdido.narration_words import second_opinion, transcribe
from urdido.prepare import merged, transcription_rate, voice
from urdido.sources.model import RecordingRefused

#: The script's sentences read where none is given, and the reads of each spelling.
SENTENCES, SEEDS = 2, 3


def says(text: str, name: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text or ""))


def sentences_of(takes: Takes, name: str, language: str) -> list[tuple[str, str]]:
    """The script's shortest sentences that say the name, each with its line."""
    found: dict[str, str] = {}
    for line, texts in takes.lines.items():
        for said in re.split(r"(?<=[.!?…])\s+", (texts or {}).get(language) or ""):
            if says(said, name):
                found.setdefault(said.strip(), line)
    ranked = sorted(found.items(), key=lambda row: len(row[0]))
    # a name read alone, or nearly, says little of how a sentence carries it
    whole = [row for row in ranked if len(row[0].split()) > 2] or ranked
    return [(line, said) for said, line in whole[:SENTENCES]]


def plan(takes: Takes, name, tried, sentences, language, seeds) -> list[dict]:
    """Every read: its spelling, sentence, line, seed, text sent and file name."""
    rows = []
    for spelling in tried:
        script = {**takes.script}
        declared = {**((script.get("pronounce") or {}).get(language) or {})}
        script["pronounce"] = {language: {**declared, name: spelling}}
        reader = Takes(script, takes.folder)
        for line, said in sentences:
            base = takes.voice_of(line)["seed"]
            for n in range(seeds):
                seed = None if base is None else int(base) + n
                text = reader.spoken(language, said)
                read_as = [text, takes.voice_of(line), takes.instruct(line, said), n]
                rows.append(
                    {
                        "key": hashlib.sha256(
                            json.dumps(read_as, sort_keys=True).encode()
                        ).hexdigest()[:12],
                        "spelling": spelling,
                        "sentence": said,
                        "line": line,
                        "seed": seed,
                        "text": text,
                        "script": script,
                    }
                )
    return rows


def payloads(takes: Takes, rows, language, out) -> list[dict]:
    """The reads as voice.lines payloads, one for each voice."""
    groups: dict[str, dict] = {}
    for row in {row["key"]: row for row in rows}.values():
        said_by = takes.voice_of(row["line"])
        group = groups.setdefault(
            json.dumps(said_by, sort_keys=True),
            {
                "voice": said_by["voice"],
                "model": said_by["model"],
                "out": out,
                "lines": [],
                **{k: said_by[k] for k in DELIVERY if said_by[k] is not None},
            },
        )
        line = {"key": row["key"], "locale": language, "text": row["text"]}
        if row["seed"] is not None:
            line["seed"] = row["seed"]
        if (how := takes.instruct(row["line"], row["sentence"])) is not None:
            line["instruct"] = how
        group["lines"].append(line)
    return list(groups.values())


def judge(row: dict, words: list[dict], name: str, language: str) -> str | None:
    """What was heard in the name's place, or None where the name was heard."""
    script = row["script"]
    said = heard.compare(
        row["sentence"],
        words,
        script["pronounce"][language],
        script.get("lexicon"),
        heard.level(script, language),
    )
    parts = {best.bare(word) for word in [name, *name.split()]}
    for lost in said["refused"]:
        if best.bare(lost["word"]) in parts:
            return best.trimmed(lost["heard"])
    at = [lost["at"] for lost in said["missing"] if best.bare(lost["word"]) in parts]
    if not at:
        return None
    instead = [
        came["word"]
        for came in said["added"]
        if any(0 <= came["at"] - lost <= best.INSTEAD for lost in at)
    ]
    return best.trimmed(" ".join(instead)) or "nothing"


def spell(args) -> dict:
    """Price the reads, or with `--execute` read, hear and judge them."""
    from urdido.build import Build

    build = Build(
        Path(args.declaration),
        SimpleNamespace(
            language=args.language, plan=True, cards=False, voice_only=True
        ),
    )
    root = Path(args.root).resolve() if args.root else build.here
    script = build.load(build.decl["narration"]["script"])
    takes = Takes(script, build.path(build.decl["narration"]["takes"]))
    if args.seeds < 1:
        raise ValueError("--seeds needs at least one read of each spelling")
    given = args.sentence or []
    if wrong := [said for said in given if not says(said, args.name)]:
        raise ValueError(f'"{wrong[0]}" does not say {args.name} as it is written')
    of_script = sentences_of(takes, args.name, args.language)
    if not given and not of_script:
        raise ValueError(
            f"no line of the script says {args.name} in {args.language}; give one or "
            "more with --sentence"
        )
    carrier = of_script[0][0] if of_script else next(iter(takes.lines))
    sentences = [(carrier, said) for said in given] or of_script
    declared = ((script.get("pronounce") or {}).get(args.language) or {}).get(args.name)
    tried = list(dict.fromkeys([declared or args.name, *(args.tried or [])]))
    rows = plan(takes, args.name, tried, sentences, args.language, args.seeds)

    profiles = providers.config(root).get("service", {})
    model = takes.voice_of(carrier)["model"]
    priced = [n for n, p in profiles.items() if model in p.get("prices", {})]
    service = args.service or (priced[0] if len(priced) == 1 else None)
    if service not in profiles:
        raise ValueError("name the service that reads this voice with --service")
    profile = profiles[service]
    free = not profile.get("prices")
    folder = providers.work_dir(root, "urdido", "spell")
    folder.mkdir(parents=True, exist_ok=True)
    out = folder.resolve().relative_to(Path(root).resolve()).as_posix()
    files = []
    for n, payload in enumerate(
        payloads(takes, rows, args.language, out + "/{locale}/{key}.mp3")
    ):
        file = folder / f"lines-{n}.json"
        file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), "utf-8")
        files.append((file, [line["key"] for line in payload["lines"]]))
    quote = merged([voice(root, f, args.language, service) for f, _ in files])
    new = quote.get("voice") or []
    price = sum(row.get("price") or 0 for row in new)
    unit = quote.get("unit")
    timed = [row.get("seconds") for row in new]
    cost = (
        "free"
        + (f", about {sum(timed):g} s of the local voice's time" if all(timed) else "")
        if free
        else f"{price:g} {unit} and the transcription"
    )
    print(
        f"spell: spellings {len(tried)}, sentences {len(sentences)}, reads of each "
        f"{args.seeds}: {len(new)} to read, {cost}"
    )
    report = {"name": args.name, "price": price, "unit": unit, "spellings": []}
    if not args.execute:
        print("spell: nothing read; add --execute to read them")
        return report
    ceiling = args.max_cost
    if not free and (ceiling is None or not math.isfinite(ceiling) or ceiling < 0):
        raise RecordingRefused("reading with a priced service needs --max-cost")
    rate = 0.0 if free else transcription_rate(profile, unit)
    if rate is None:
        raise RecordingRefused("declare prices.scribe_v1 before buying transcription")
    if not free and price > ceiling + 1e-9:
        raise RecordingRefused("the reads' estimate exceeds --max-cost")
    spent = price
    # the voice and the budget are prepare's too, so one of them reads at a time
    lock = providers.work_dir(root, "prepare", "EXECUTING.lock")
    with runlock.terminable():
        runlock.acquire(lock, "urdido spell")
        try:
            for file, keys in files:
                voice(root, file, args.language, service, keys=keys, spend=True)
            for row in rows:
                audio = folder / args.language / f"{row['key']}.mp3"
                row["file"] = audio
                if not audio.is_file():
                    raise Refused(f"{audio}: the service answered no clip")
                if not free and not _heard(audio):
                    spent += media.seconds(str(audio)) * rate
                    if spent > ceiling + 1e-9:
                        raise RecordingRefused(
                            "the transcription passes --max-cost; the clips are kept"
                        )
                row["instead"] = hear(
                    row, root, args, script, profile, free, build.decl
                )
        finally:
            runlock.release(lock)
    for spelling in tried:
        mine = [row for row in rows if row["spelling"] == spelling]
        report["spellings"].append(
            {
                "spelling": spelling,
                "declared": spelling == declared,
                "reads": len(mine),
                "passed": sum(1 for row in mine if row["instead"] is None),
                "heard": dict(
                    Counter(r["instead"] for r in mine if r["instead"]).most_common()
                ),
                "clips": [
                    {
                        "file": str(row["file"]),
                        "sentence": row["sentence"],
                        "seed": row["seed"],
                        "instead": row["instead"],
                    }
                    for row in mine
                ],
            }
        )
    report["spellings"].sort(key=lambda s: -s["passed"])  # a tie keeps the order read
    said = folder / f"{re.sub(r'[^A-Za-z0-9_-]+', '-', args.name)}.{args.language}.json"
    said.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", "utf-8")
    show(report)
    print(f"spell: {said}")
    return report


def _heard(audio: Path) -> bool:
    try:
        keywords.word_record(audio)
        return True
    except (RecordingRefused, ValueError, KeyError, OSError):
        return False


def hear(row, root, args, script, profile, free, decl) -> str | None:
    """Transcribe one clip as `prepare` does, and judge the name in it."""
    audio = row["file"]
    local = (
        providers.Heard(
            root,
            audio.resolve().relative_to(Path(root).resolve()).as_posix(),
            row["text"],
        )
        if free
        else None
    )
    transcribe(
        audio,
        decl["video"]["languages"][args.language],
        transcriber=local,
        base_url=profile.get("base", "https://api.elevenlabs.io"),
        key_env=profile.get("key_env", "ELEVENLABS_API_KEY"),
    )
    if local and script.get("second_hearing"):
        other = providers.Heard(root, local.take, local.text, script["second_hearing"])
        try:
            second_opinion(
                audio,
                lambda words: heard.compare(
                    row["sentence"],
                    words,
                    row["script"]["pronounce"][args.language],
                    script.get("lexicon"),
                    heard.level(script, args.language),
                ),
                lambda: other(audio.name, b"", args.language),
            )
        except (UrdidoError, RecordingRefused, ValueError, OSError) as exc:
            print(f"spell: {audio.name} had no second hearing: {str(exc)[:200]}")
    return judge(row, keywords.word_record(audio), args.name, args.language)


def show(report: dict) -> None:
    """Each spelling, the most passes first, and its clips to listen to."""
    for row in report["spellings"]:
        lost = ", ".join(f'"{form}" {n}' for form, n in row["heard"].items())
        print(
            f'\n"{row["spelling"]}"{" (declared)" if row["declared"] else ""}: '
            f"{row['passed']} of {row['reads']} passed"
            + (f"; heard instead: {lost}" if lost else "")
        )
        for clip in row["clips"]:
            verdict = f'heard "{clip["instead"]}"' if clip["instead"] else "passed"
            print(f"  {verdict:24}  {clip['file']}")
    print("\nA pass is what the transcriber wrote: listen before you choose.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="urdido spell",
        description="Read spellings of a name aloud before the script declares one.",
    )
    parser.add_argument("declaration", type=Path, help="the video's .toml")
    parser.add_argument("--language", required=True, help="the narration's language")
    parser.add_argument("--name", required=True, help="the name, as the script has it")
    parser.add_argument(
        "--try",
        dest="tried",
        action="append",
        metavar="SPELLING",
        help="a spelling to read; repeat it for more",
    )
    parser.add_argument(
        "--sentence",
        action="append",
        help="a sentence that says the name (default: the script's shortest two)",
    )
    parser.add_argument(
        "--seeds",
        type=int,
        default=SEEDS,
        help=f"reads of each spelling in each sentence (default: {SEEDS})",
    )
    parser.add_argument(
        "--execute", action="store_true", help="read them; without it, only the price"
    )
    parser.add_argument(
        "--max-cost", type=float, help="the ceiling of a priced service"
    )
    parser.add_argument("--root", type=Path, help="the project's root")
    parser.add_argument("--service", help="the project's narration service profile")
    spell(parser.parse_args(argv))
    return 0
