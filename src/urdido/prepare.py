"""VM60 / PW703: plan and explicitly authorize one coherent narration preparation."""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import math
import os
import re
import subprocess
import uuid
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from types import SimpleNamespace

from urdido import (
    best,
    heard,
    keywords,
    media,
    prosody,
    providers,
    reference,
    runlock,
    takelog,
)
from urdido.build import Build
from urdido.cache import file_hash
from urdido.errors import UrdidoError
from urdido.narration import Takes
from urdido.narration_words import second_opinion, transcribe
from urdido.sources.model import RecordingRefused


def opening(script_file, language):
    """VM29's opening gate, in Python (UR30): refuse before any take is bought."""
    from urdido import opening as gate

    gate.check(json.loads(Path(script_file).read_text("utf-8-sig")), language)


def voice(
    root,
    lines_file,
    language,
    service,
    *,
    keys=None,
    spend=False,
    retake=None,
    reason=None,
):
    """The voice seam (UR25): plan or buy the listed takes; `retake` names current takes
    to buy again, with the `reason` voice.lines keeps in each new record (UR44)."""
    extra = {"retake": list(retake), "reason": reason} if retake else {}
    return providers.voice_lines(
        root,
        str(lines_file),
        language,
        service,
        keys=keys or None,
        spend=spend,
        **extra,
    )


def grouped(takes, selected, language, out, stepped=()) -> list[dict]:
    """UR80: the selected lines as one voice.lines payload per speaker, each with its
    speaker's voice, model and delivery (the script's, for lines no speaker reads).
    UR113: each line carries its `seed` and `instruct` where its voice declares them,
    a take in `stepped` the seed after the one it was read with."""
    from urdido.narration import DELIVERY

    groups: dict[str, dict] = {}
    for name in bought_as(takes, selected, language):
        said_by = takes.voice_of(name)
        key = json.dumps(said_by, sort_keys=True)
        group = groups.setdefault(
            key,
            {
                "voice": said_by["voice"],
                "model": said_by["model"],
                "out": out,
                "lines": [],
                **{k: said_by[k] for k in DELIVERY if said_by[k] is not None},
            },
        )
        text = takes.text_of(name, language)
        line = {
            "key": name,
            "locale": language,
            "text": takes.said(name, language, text),
        }
        seed = takes.seed_of(name, language)
        if seed is not None:
            line["seed"] = (
                best.next_seed(Path(takes.source_file(language, name)), seed)
                if name in stepped
                else seed
            )
        if (instruct := takes.instruct(name, text)) is not None:
            line["instruct"] = instruct
        group["lines"].append(line)
    return list(groups.values())


def seed_read(audio) -> int | None:
    """The seed a take was read with, as its record keeps it (UR113)."""
    seed = (best.record(Path(audio)).get("details") or {}).get("take", {}).get("seed")
    return seed if isinstance(seed, int) and not isinstance(seed, bool) else None


def bought_as(takes, selected, language) -> list[str]:
    """UR83: the takes the selected lines are bought as, a by_sentence line as one take
    per sentence (`<line>.s<k>`)."""
    from urdido.sentences import expand

    return expand(takes.script, selected, takes.lines, language)


def join_lines(takes, selected, language) -> list[str]:
    """UR83: join each selected by_sentence line whose sentence takes are all current
    and heard, where its take is not already their join; the lines joined."""
    from urdido import sentences

    done = []
    for name in selected:
        if not sentences.by_sentence(takes.script, name):
            continue
        out = Path(takes.source_file(language, name))
        text = takes.lines[name][language]
        parts = takes.parts(str(out), language, text)
        files = [Path(part) for _, part, _ in parts]
        if not all(takes.current(part, language, said) for _, part, said in parts):
            continue
        if sentences.joined(out, files, takes.breath()):
            continue
        sentences.join(files, out, takes.breath())
        done.append(name)
    return done


def merged(answers: list[dict]) -> dict:
    """voice.lines' answers for each speaker's lines, read as one."""
    if len(answers) == 1:
        return answers[0]
    out: dict = {"spent": any(a.get("spent") for a in answers)}
    for key in ("voice", "current", "adoptable", "voiced", "not_voiced"):
        rows = [row for a in answers for row in a.get(key, [])]
        if rows or any(key in a for a in answers):
            out[key] = rows
    units = [a.get("unit") for a in answers if a.get("unit")]
    out["unit"] = units[0] if units else None
    left = [a["left"] for a in answers if a.get("left") is not None]
    out["left"] = min(left) if left else None
    out["price"] = sum(a.get("price") or 0 for a in answers)
    stopped = [a["stopped_by"] for a in answers if a.get("stopped_by")]
    if stopped:
        out["stopped_by"] = "; ".join(stopped)
    return out


def suggestions(words, phrase):
    """Actual transcript spans for human review; none is accepted as an anchor."""
    target = keywords.fold(phrase)
    size = max(1, len(phrase.split()))
    candidates = []
    for first in range(len(words)):
        for count in range(max(1, size - 2), size + 3):
            chosen = words[first : first + count]
            if len(chosen) != count:
                continue
            text = " ".join(w["text"] for w in chosen)
            score = SequenceMatcher(None, target, keywords.fold(text)).ratio()
            if score >= 0.45:
                candidates.append(
                    {
                        "heard": text,
                        "start": chosen[0]["start"],
                        "end": chosen[-1]["end"],
                        "similarity": round(score, 4),
                        "requires_review": True,
                    }
                )
    return sorted(candidates, key=lambda c: -c["similarity"])[:3]


def assessments(name, audio, highlight_lines, beats, aliases):
    try:
        words = keywords.word_record(audio)
    except (RecordingRefused, ValueError, KeyError, OSError):
        return []
    result, cursor = [], 0
    for i, item in enumerate(highlight_lines.get(name, [])):
        phrase = item.get("hear", item["show"])
        found = keywords.matches(words, phrase, cursor, aliases=aliases)
        row = {"kind": "highlight", "field": f"lines.{name}.{i}.hear", "text": phrase}
        if found:
            cursor = found[0][1]
            row["status"] = "matched"
        else:
            row.update(status="needs_review", candidates=suggestions(words, phrase))
        result.append(row)
    for i, beat in enumerate(beats):
        if "from_word" not in beat:
            continue
        spec = beat["from_word"]
        phrase = spec if isinstance(spec, str) else spec["text"]
        row = {
            "kind": "beat",
            "beat": beat.get("id", f"{name}-{i}"),
            "field": "from_word",
            "text": phrase,
        }
        try:
            keywords.anchor(audio, spec, aliases=aliases)
            row["status"] = "matched"
        except RecordingRefused as exc:
            row.update(
                status="needs_review",
                reason=str(exc),
                candidates=suggestions(words, phrase),
            )
        result.append(row)
    return result


def transcription_rate(profile, unit):
    price = profile.get("prices", {}).get("scribe_v1")
    if not price:
        return None
    divisors = {"second": 1, "minute": 60, "hour": 3600}
    rate = price.get("rate")
    if (
        price.get("per") not in divisors
        or not isinstance(rate, (int, float))
        or isinstance(rate, bool)
        or not math.isfinite(rate)
        or rate < 0
        or price.get("unit", unit) != unit
    ):
        raise ValueError(
            "Scribe price needs a finite rate per second/minute/hour in the "
            "voice quote's unit"
        )
    return rate / divisors[price["per"]]


def prepare(args, retake=(), reason=None):
    """Plan, or with `--execute` buy and transcribe, the selected takes. `retake` names
    current takes voice.lines buys again (UR44), each with `reason`."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.language):
        raise ValueError("invalid narration language")
    build = Build(
        Path(args.declaration),
        SimpleNamespace(
            language=args.language, plan=True, cards=False, voice_only=True
        ),
    )
    root = Path(args.root).resolve() if args.root else build.here
    script_file = Path(build.path(build.decl["narration"]["script"]))
    script = build.load(build.decl["narration"]["script"])
    takes = Takes(script, build.path(build.decl["narration"]["takes"]))
    # UR124: a line the script gives a file for in this language is never bought.
    from urdido.sentences import line_of as line_of_take

    given = [name for name in takes.lines if takes.given_file(args.language, name)]
    asked = [line_of_take(name) for name in [*(args.take or []), *retake]]
    if refused := sorted({name for name in asked if name in given}):
        raise ValueError(
            f"{', '.join(refused)}: the script gives this take as a file, so prepare "
            "never buys it; drop it from given to buy it"
        )
    selected = args.take or [name for name in takes.lines if name not in given]
    if (
        len(set(selected)) != len(selected)
        or set(selected) - set(takes.lines)
        or any(not re.fullmatch(r"[A-Za-z0-9_-]+", name) for name in selected)
    ):
        raise ValueError("select known narration takes once each")
    authorized = set(args.authorize_take or [])
    if authorized - set(selected):
        raise ValueError("authorized takes must be part of this plan's selection")
    if args.max_cost is not None and (
        not math.isfinite(args.max_cost) or args.max_cost < 0
    ):
        raise ValueError("--max-cost must be a finite nonnegative estimate ceiling")
    opening(script_file, args.language)
    config_file = providers.config_file(root)
    config = providers.config(root)
    profiles = config.get("service", {})
    matching = [
        name
        for name, profile in profiles.items()
        if script["model"] in profile.get("prices", {})
    ]
    service = args.service or (matching[0] if len(matching) == 1 else None)
    if service not in profiles:
        raise ValueError(
            "select the Polyweave service profile pricing this narration model"
        )
    profile = profiles[service]
    # UR75: a service with no prices (a voice on this machine) costs time, not money:
    # no --max-cost, and its takes are heard by the provider's local transcriber.
    free = not profile.get("prices")
    folder = Path(takes.folder).resolve()
    if not folder.is_relative_to(root):
        raise ValueError(
            "the narration folder must stay inside the Polyweave project root"
        )
    inputs = {script_file: file_hash(script_file), config_file: file_hash(config_file)}
    from urdido.sentences import by_sentence, line_of

    units = bought_as(takes, selected, args.language)
    retake = [
        name
        for name in bought_as(takes, retake, args.language)
        if line_of(name) in selected and name in units
    ]
    # UR113: a retake under a declared seed is read with the next one, or it reads the
    # same.
    payloads = grouped(
        takes,
        selected,
        args.language,
        folder.relative_to(root).as_posix() + "/{locale}/{key}.mp3",
        stepped=retake,
    )
    identity = hashlib.sha256(
        json.dumps(payloads, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()[:16]
    work = providers.work_dir(root, "prepare", identity)
    work.mkdir(parents=True, exist_ok=True)
    answers = []
    for n, payload in enumerate(payloads):
        lines_file = work / ("lines.json" if n == 0 else f"lines-{n}.json")
        lines_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        mine = {line["key"] for line in payload["lines"]}
        answers.append(
            voice(
                root,
                lines_file,
                args.language,
                service,
                retake=[name for name in retake if name in mine],
                reason=reason,
            )
        )
    quote = merged(answers)
    if quote.get("spent"):
        raise RuntimeError("voice.lines reported spending during a dry plan")
    for row in [
        *quote.get("voice", []),
        *quote.get("current", []),
        *quote.get("adoptable", []),
    ]:
        if (
            row.get("key") not in units
            or row.get("locale") != args.language
            or (root / row["out"]).resolve()
            != Path(takes.source_file(args.language, row["key"])).resolve()
        ):
            raise RuntimeError(
                "voice plan changed the selected language, take or output path"
            )
        if "price" in row and (
            not isinstance(row["price"], (int, float))
            or isinstance(row["price"], bool)
            or not math.isfinite(row["price"])
            or row["price"] < 0
        ):
            raise RuntimeError("voice plan returned an invalid estimate")
    adopted = {row["key"] for row in quote.get("adoptable", [])}
    unchanged = {
        name
        for name in units
        if name not in retake
        and takes.current(
            takes.source_file(args.language, name),
            args.language,
            takes.text_of(name, args.language),
        )
    }
    pending = {
        row["key"]: row
        for row in quote.get("voice", [])
        if row["key"] not in adopted and row["key"] not in unchanged
    }
    remaining_voice = set(pending)
    if set(pending) - set(units):
        raise RuntimeError("voice plan included an unselected take")

    def voice_left(name):
        """Whether a line still waits on a take of its own or of one of its
        sentences."""
        return any(line_of(unit) == name for unit in remaining_voice)

    unit = quote.get("unit")
    rate = 0.0 if free else transcription_rate(profile, unit)
    timed = [row.get("seconds") for row in pending.values()]
    aliases = keywords.aliases(script, args.language)
    keywords.normalizer(aliases)
    document = (
        build.load(build.decl["source"]["declaration"])
        if (build.decl.get("source") or {}).get("kind") == "illustrated"
        else {}
    )
    highlights = (
        build.load(build.decl["highlights"]["declaration"])
        if build.decl.get("highlights")
        else {"lines": {}}
    )
    for file, sha in build.input_hashes.items():
        inputs[file] = sha
    report = {
        "voice": script["voice"],
        "model": script["model"],
        "language": args.language,
        "pronounce": script.get("pronounce", {}).get(args.language, {}),
        "authorized": sorted(authorized),
        "unit": unit,
        "voice_estimate": sum(row["price"] for row in pending.values()),
        "free": free,
        "voice_seconds": round(sum(timed), 1) if timed and None not in timed else None,
        "transcription_rate_per_second": rate,
        "quote": quote,
        "takes": [],
        "executed": [],
        "estimated_spent": 0.0,
        "status": "planned",
        "aliases": aliases,
        "speech_review": [],
        "reused_existing_takes": sorted(unchanged),
        "read_by": {
            name: takes.speaker_of(name) for name in selected if takes.speaker_of(name)
        },
        "inputs": [{"file": str(path), "sha256": sha} for path, sha in inputs.items()],
    }

    def bounds_of(name):
        """What a line's take is held to: its voice's approved takes, then the person's
        recording (UR141), then the script's bounds."""
        recording = takes.reference_of(name)
        return prosody.rules(
            script.get("prosody"),
            prosody.profile(takes.folder, takes.voice_of(name)["voice"]),
            reference.bounds(root, build.path(recording)) if recording else None,
        )

    def verify_inputs():
        if any(file_hash(path) != sha for path, sha in inputs.items()):
            raise RecordingRefused(
                "prepare inputs changed after quotation; run a new plan"
            )

    def states():
        rows = []
        for name in selected:
            audio = Path(takes.take_file(args.language, name))
            current = not voice_left(name) and takes.current(
                str(audio), args.language, takes.lines[name][args.language]
            )
            try:
                words = keywords.word_record(audio) if current else None
            except (RecordingRefused, ValueError, KeyError, OSError):
                words = None
            beats = document.get("scenes", {}).get(name, [])
            said = (
                heard.compare(
                    takes.lines[name][args.language],
                    words,
                    report["pronounce"],
                    script.get("lexicon"),
                    heard.level(script, args.language),
                )
                if words
                else None
            )
            if said and said["refused"]:
                # UR157: what was heard in a refused name's place, over every take.
                tally: dict = {}
                for unit_name in units:
                    if line_of(unit_name) == name:
                        best.instead(
                            Path(takes.source_file(args.language, unit_name)),
                            takes.text_of(unit_name, args.language),
                            script,
                            args.language,
                            into=tally,
                        )
                for lost in said["refused"]:
                    entry = tally.get(best.bare(lost["word"]))
                    if entry:
                        lost.update(
                            takes=entry["takes"],
                            instead=entry["heard"],
                            change=best.door(lost["word"], entry, script),
                            told=best.told(lost["word"], entry, script),
                        )
            sounded = []
            # UR89: a flat, rushed or falling-question sentence never reaches the owner,
            # held to its voice's profile where the owner approved enough of its takes.
            bounds = bounds_of(name)
            # UR95: a last word cut short is measured on every heard take.
            unmeasured = None
            if words:
                try:
                    sounded = prosody.check(
                        takes.lines[name][args.language], words, str(audio), bounds
                    )
                except (OSError, subprocess.CalledProcessError) as exc:
                    unmeasured = f"its samples could not be read: {exc}"
            rows.append(
                {
                    "take": name,
                    "voice_current": current,
                    "voice_needed": voice_left(name),
                    "transcript_current": words is not None,
                    "heard": said,
                    "prosody": sounded,
                    **({"prosody_unmeasured": unmeasured} if unmeasured else {}),
                    "transcription_estimate": media.seconds(str(audio)) * rate
                    if current and words is None and rate is not None
                    else (0 if words is not None else None),
                    "impacts": {
                        "beats": [
                            b.get("id", f"{name}-{i}") for i, b in enumerate(beats)
                        ],
                        "word_anchored_beats": [
                            b.get("id", f"{name}-{i}")
                            for i, b in enumerate(beats)
                            if "from_word" in b
                        ],
                        "highlight_labels": [
                            line["show"] for line in highlights["lines"].get(name, [])
                        ],
                        "translated_caption_tracks": list(
                            build.decl.get("captions", {}).get("translations", {})
                        ),
                        "following_takes_may_move": list(takes.lines)[
                            list(takes.lines).index(name) + 1 :
                        ],
                    },
                    "anchors": assessments(
                        name, audio, highlights["lines"], beats, aliases
                    )
                    if current and words is not None
                    else [],
                }
            )
        return rows

    report["takes"] = states()
    report["planned_takes"] = copy.deepcopy(report["takes"])
    lock = providers.work_dir(root, "prepare", "EXECUTING.lock")
    acquired = False
    signals = contextlib.ExitStack()

    def hold():
        """UR136: the lock names its owner, a dead owner's lock is taken over, and a
        stop by signal still unwinds to release it."""
        nonlocal acquired
        if acquired:
            return
        signals.enter_context(runlock.terminable())
        taken_over = runlock.acquire(lock, "urdido prepare")
        acquired = True
        if taken_over:
            report["stale_lock_taken_over"] = taken_over
            print(
                f"prepare: took over a stale lock from pid "
                f"{taken_over.get('pid')} ({lock})"
            )

    try:
        verify_inputs()
        if args.execute:
            if not authorized and any(
                row["voice_needed"] or not row["transcript_current"]
                for row in report["takes"]
            ):
                raise RecordingRefused(
                    "no changed takes authorized; add --authorize-take NAME to "
                    "execute their preparation"
                )
            paid = [
                row
                for row in report["takes"]
                if row["take"] in authorized
                and (row["voice_needed"] or not row["transcript_current"])
            ]
            if paid and not free and (args.max_cost is None or not unit):
                raise RecordingRefused(
                    "authorized preparation needs --max-cost and a priced service unit"
                )
            if paid and not free and rate is None:
                raise RecordingRefused(
                    f"declare prices.scribe_v1 in {config_file} with a rate "
                    "per second/minute/hour before authorizing transcription"
                )
            keys = [
                name
                for name in units
                if name in pending and line_of(name) in authorized
            ]
            price = sum(pending[name]["price"] for name in keys)
            ceiling = args.max_cost if args.max_cost is not None else math.inf
            if paid and quote.get("left") is not None:
                ceiling = min(ceiling, float(quote["left"]))
            report["estimate_ceiling"] = ceiling if math.isfinite(ceiling) else None
            if paid and price > ceiling + 1e-9:
                raise RecordingRefused("authorized voice estimate exceeds --max-cost")
            if paid:
                hold()
            verify_inputs()
            bought_now: set = set()

            def payload_of(name):
                return next(
                    p
                    for p in payloads
                    if any(line["key"] == name for line in p["lines"])
                )

            def scorer(name):
                """What scores a take of a line by the script as it is now; None for a
                take with no word times of its own."""
                text = takes.text_of(name, args.language)
                bounds = bounds_of(name)

                def scored(file):
                    try:
                        words = keywords.word_record(file)
                    except (RecordingRefused, ValueError, KeyError, OSError):
                        return None
                    return best.score(
                        text, words, str(file), script, args.language, bounds
                    )

                return scored

            def settle(name, audio, found, kept):
                """Put the kept take in place and write the line's ledger."""
                aside = best.put_in_place(kept, audio)
                renamed = {kept: audio, audio: aside} if aside else {}
                best.ledger(
                    audio,
                    takes.text_of(name, args.language),
                    (script.get("directions") or {}).get(line_of(name)),
                    [(renamed.get(file, file), scores) for file, scores in found],
                    audio,
                )

            def reuse(name):
                """UR156: a take in place the script refuses is judged against those set
                aside beside it, by the script as it is now, before anything is bought.
                A lexicon entry written since can let one of them pass, at no cost: each
                take keeps its word times. Only fewer refusals move a take."""
                audio = Path(takes.source_file(args.language, name))
                scored = scorer(name)
                now = scored(audio)
                if now is None or not now["refused"]:
                    return
                found = [(audio, now)] + [
                    (file, scores)
                    for file in best.candidates(audio)[1:]
                    if (scores := scored(file)) is not None
                ]
                kept, scores = min(found, key=lambda row: best.rank(row[1]))
                if scores["refused"] >= now["refused"]:
                    return
                hold()
                cleared = best.cleared(audio, kept, scores)
                settle(name, audio, found, kept)
                takes.keep_seed(name, args.language, seed_read(audio))
                report["executed"].append(
                    {
                        "stage": "take_from_disk",
                        "take": name,
                        "was": kept.name,
                        "of": len(found),
                        "refused_in_place": now["found"]["refused"],
                        "no_longer_refused": cleared,
                    }
                )
                print(
                    f"prepare: {name} now has a take already on disk ({kept.name}, the "
                    f"best of {len(found)}): the one in place is refused for "
                    + ", ".join(f'"{word}"' for word in now["found"]["refused"])
                )

            def give_up(name, audio, scored):
                """UR159: whether the line's last takes all lost the same names and
                nothing else, which no new seed mends; said, with what was heard."""
                history = [s for f in best.in_order(audio) if (s := scored(f))]
                names = best.lost_names(history)
                if not names:
                    return False
                tally = best.instead(
                    audio, takes.text_of(name, args.language), script, args.language
                )
                report["executed"].append(
                    {
                        "stage": "stopped_buying",
                        "take": name,
                        "names": names,
                        "takes": len(history),
                        "instead": {
                            word: tally[best.bare(word)]["heard"] for word in names
                        },
                        "change": "pronounce or lexicon",
                    }
                )
                print(
                    f"prepare: {name}: no more takes bought, the last {best.LOST} were "
                    "refused only for "
                    + ", ".join(f'"{word}"' for word in names)
                    + "; change its pronounce or its lexicon entry, or ask for one "
                    "more with --retake"
                )
                return True

            def choose(name, best_of, hear):
                """UR90: score the take in place, buy it again while it is not clean and
                the ceiling allows, keep the best and write its ledger."""
                audio = Path(takes.source_file(args.language, name))
                scored = scorer(name)
                tries, before = 1, None
                read = [takelog.reading(audio)]
                while tries < best_of:
                    now = scored(audio)
                    if now is None or best.clean(now) or best.repeated(now, before):
                        break
                    if now["refused"] and give_up(name, audio, scored):
                        break
                    before = now
                    again = pending[name]["price"] + media.seconds(str(audio)) * rate
                    if report["estimated_spent"] + again > ceiling + 1e-9:
                        break  # another take and its hearing would pass the ceiling
                    one = work / f"best-of-{name}.json"
                    group = payload_of(name)
                    # UR113: the same seed would read the same take again; step it.
                    lines = [
                        dict(line) for line in group["lines"] if line["key"] == name
                    ]
                    for line in lines:
                        if "seed" in line:
                            line["seed"] = best.next_seed(audio, line["seed"])
                    one.write_text(
                        json.dumps(
                            {**group, "lines": lines}, ensure_ascii=False, indent=2
                        )
                        + "\n",
                        encoding="utf-8",
                    )
                    answer = voice(
                        root,
                        one,
                        args.language,
                        service,
                        keys=[name],
                        spend=True,
                        retake=[name],
                        reason=f"best of {best_of}: take {tries} was not clean",
                    )
                    if not answer.get("voiced"):
                        break
                    report["estimated_spent"] += pending[name]["price"]
                    takes.keep_seed(name, args.language, seed_read(audio))
                    words_aside(root, audio)
                    hear(name)
                    tries += 1
                    read.append(takelog.reading(audio))
                    report["executed"].append(
                        {"stage": "best_of", "take": name, "try": tries}
                    )
                found = [
                    (file, scores)
                    for file in best.candidates(audio)
                    if (scores := scored(file)) is not None
                ]
                if not found:
                    return
                kept = min(found, key=lambda row: best.rank(row[1]))[0]
                takelog.write(
                    root,
                    video=build.decl["video"].get("name"),
                    line=name,
                    language=args.language,
                    read=read,
                    scored=[(takelog.sha(file), scores) for file, scores in found],
                    kept=takelog.sha(kept),
                )
                settle(name, audio, found, kept)

            if keys:
                # UR80: one purchase per speaker, each in its own voice and delivery.
                bought = []
                for n, payload in enumerate(payloads):
                    mine = [
                        line["key"] for line in payload["lines"] if line["key"] in keys
                    ]
                    if not mine:
                        continue
                    purchase_file = work / (
                        "authorized-lines.json"
                        if n == 0
                        else f"authorized-lines-{n}.json"
                    )
                    purchase_file.write_text(
                        json.dumps(
                            {
                                **payload,
                                "lines": [
                                    line
                                    for line in payload["lines"]
                                    if line["key"] in mine
                                ],
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                        + "\n",
                        encoding="utf-8",
                    )
                    bought.append(
                        voice(
                            root,
                            purchase_file,
                            args.language,
                            service,
                            keys=mine,
                            spend=True,
                            retake=[name for name in mine if name in retake],
                            reason=reason,
                        )
                    )
                answer = merged(bought)
                again = [name for name in keys if name in retake]
                report["executed"].append({"stage": "voice", "answer": answer})
                for name in again:
                    words_aside(root, Path(takes.source_file(args.language, name)))
                report["speech_review"].extend(
                    {
                        "kind": "voice_check",
                        "take": row["key"],
                        "status": "needs_review",
                        "failed": row["failed"],
                    }
                    for row in answer.get("voiced", [])
                    if row.get("failed")
                )
                voiced = {row["key"] for row in answer.get("voiced", [])}
                if voiced - set(keys):
                    raise RuntimeError("voice.lines generated an unauthorized take")
                bought_now |= voiced
                # UR152: a retake is current under the seed it stepped to, or else it is
                # never heard nor scored, and the old take is kept without comparison.
                for name in voiced & set(again):
                    source = takes.source_file(args.language, name)
                    takes.keep_seed(name, args.language, seed_read(source))
                report["estimated_spent"] += sum(
                    pending[name]["price"] for name in voiced
                )
                fulfilled = voiced | {row["key"] for row in answer.get("current", [])}
                remaining_voice.difference_update(fulfilled)

            def hear(name):
                """Transcribe one take, unless its word times are current."""
                audio = Path(takes.take_file(args.language, name))
                if name in remaining_voice or not takes.current(
                    str(audio), args.language, takes.text_of(name, args.language)
                ):
                    return  # a provider budget stop never transcribes the old voice
                try:
                    keywords.word_record(audio)
                    return
                except (RecordingRefused, ValueError, KeyError, OSError):
                    pass
                verify_inputs()
                estimate = media.seconds(str(audio)) * rate
                if report["estimated_spent"] + estimate > ceiling + 1e-9:
                    raise RecordingRefused(
                        "transcription estimate exceeds the remaining "
                        "project/--max-cost ceiling; generated takes were kept"
                    )
                heard_here = (
                    providers.Heard(
                        root,
                        audio.resolve().relative_to(root).as_posix(),
                        takes.sent(
                            name, args.language, takes.text_of(name, args.language)
                        ),
                    )
                    if free
                    else None
                )
                message = transcribe(
                    audio,
                    build.decl["video"]["languages"][args.language],
                    transcriber=heard_here,
                    base_url=profile.get("base", "https://api.elevenlabs.io"),
                    key_env=profile.get("key_env", "ELEVENLABS_API_KEY"),
                )
                if message.startswith("transcribed "):
                    report["estimated_spent"] += estimate
                report["executed"].append(
                    {
                        "stage": "transcription",
                        "take": name,
                        "message": message,
                        "estimate": estimate,
                    }
                )
                if script.get("second_hearing") and heard_here:
                    hear_twice(name, audio, heard_here)

            def hear_twice(name, audio, first):
                """UR150: a take the first transcriber faults is heard by the second.
                One that cannot run leaves the first hearing as it was."""
                text = takes.text_of(name, args.language)
                other = providers.Heard(
                    root, first.take, first.text, script["second_hearing"]
                )
                try:
                    said = second_opinion(
                        audio,
                        lambda words: heard.compare(
                            text,
                            words,
                            report["pronounce"],
                            script.get("lexicon"),
                            heard.level(script, args.language),
                        ),
                        lambda: other(audio.name, b"", args.language),
                    )
                except (UrdidoError, RecordingRefused, ValueError, OSError) as exc:
                    said = {"failed": str(exc)[:300]}
                    print(f"prepare: {name} had no second hearing: {said['failed']}")
                if said:
                    report["executed"].append(
                        {"stage": "second_hearing", "take": name, **said}
                    )

            heard_units = [
                name
                for name in units
                if line_of(name) in authorized
                # UR83: a by_sentence line is heard sentence by sentence, then joined.
                and not (name == line_of(name) and by_sentence(script, name))
            ]
            for name in heard_units:
                hear(name)
            # UR90: each take bought this run is scored, and bought again while it is
            # not clean, up to the script's best_of; the best is kept in place.
            best_of = int(script.get("best_of") or 1)
            for name in heard_units if best_of > 1 else []:
                if name not in bought_now:
                    continue
                choose(name, best_of, hear)
            for name in heard_units:
                if name not in bought_now and name not in remaining_voice:
                    reuse(name)
            # UR113: the seed each take in place was read with, so it stays current.
            for name in sorted(bought_now):
                takes.keep_seed(
                    name,
                    args.language,
                    seed_read(takes.source_file(args.language, name)),
                )
            for name in join_lines(
                takes, [n for n in selected if n in authorized], args.language
            ):
                report["executed"].append(
                    {"stage": "join", "take": name, "breath": takes.breath()}
                )
            verify_inputs()
            report["status"] = "prepared"
    except BaseException as exc:
        report.update(status="stopped", reason=str(exc))
        raise
    finally:
        if acquired:
            runlock.release(lock)
        signals.close()
        report["takes"] = states()
        report["needs_review"] = [
            *report["speech_review"],
            *[
                {"take": row["take"], **anchor}
                for row in report["takes"]
                for anchor in row["anchors"]
                if anchor["status"] == "needs_review"
            ],
            *[
                {"take": row["take"], "status": "misheard", **refused}
                for row in report["takes"]
                for refused in (row.get("heard") or {}).get("refused", [])
            ],
            # UR88: after both sides are read alike, any word that still
            # differs is named with its second, for a person to judge.
            *[
                {"take": row["take"], "status": status, **differs}
                for row in report["takes"]
                for status in ("missing", "added")
                for differs in (row.get("heard") or {}).get(status, [])
            ],
            *[
                {
                    "take": row["take"],
                    "status": "cut" if sounded.get("cut") else "prosody",
                    **sounded,
                }
                for row in report["takes"]
                for sounded in row.get("prosody") or []
            ],
        ]
        report["selected_takes_ready"] = (
            all(
                row["voice_current"] and row["transcript_current"]
                for row in report["takes"]
            )
            and not report["needs_review"]
        )
        if report["status"] == "prepared" and not report["selected_takes_ready"]:
            report["status"] = "needs_review" if report["needs_review"] else "partial"
        report["at"] = datetime.now(UTC).isoformat()
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        attempt = work / f"attempt-{uuid.uuid4().hex}.json"
        attempt.write_text(text, encoding="utf-8")
        pending_report = work / f"report-{uuid.uuid4().hex}.tmp"
        try:
            pending_report.write_text(text, encoding="utf-8")
            os.replace(pending_report, work / "report.json")
        finally:
            pending_report.unlink(missing_ok=True)
        cost = (
            f"free, about {report['voice_seconds']:g} s of the local voice's time"
            if free and report["voice_seconds"] is not None
            else "free"
            if free
            else f"voice estimate {report['voice_estimate']:g} {unit}"
        )
        for take, said in dict.fromkeys(
            (row["take"], row["told"])
            for row in report["needs_review"]
            if "told" in row
        ):
            print(f"prepare: {take}: {said}")
        print(f"prepare {report['status']}: {cost}; {work / 'report.json'}")
    return report


def replaced_by(root: Path, audio: Path) -> Path | None:
    """The take a retake replaced, as voice.lines records it in the new take's record
    (`details.retake.replaced`, relative to the project), or None."""
    record = Path(str(audio) + ".prov.json")
    try:
        replaced = json.loads(record.read_text("utf-8"))["details"]["retake"][
            "replaced"
        ]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return Path(root) / replaced


def words_aside(root: Path, audio: Path) -> Path | None:
    """urdido's word times of a replaced take, moved beside the take voice.lines set
    aside (`<name>.retake-<time>.words.json`), so the new take is transcribed afresh and
    the old one keeps its times. voice.lines moves the take and its record itself."""
    replaced = replaced_by(root, audio)
    words = audio.with_suffix(".words.json")
    if replaced is None or not words.exists():
        return None
    try:
        stale = json.loads(words.read_text("utf-8")).get("sha256") != file_hash(audio)
    except (OSError, ValueError):
        stale = True
    if not stale:
        return None
    target = replaced.with_suffix(".words.json")
    os.replace(words, target)
    return target


def retaken(args):
    """Buy again takes whose text is unchanged (UR7, UR44), through `prepare`.

    voice.lines counts a take current while its words, voice and model are unchanged, so
    each `--retake` take is passed as its `retake` list with `--retake-reason`: the plan
    prices it, and an authorized run buys it, voice.lines keeping the old take beside
    the new one as `<name>.retake-<time>` with its record, and putting it back when the
    purchase fails (PW720). urdido moves no take; it moves only its own word times
    beside the old one. A bought retake is recorded with its reason in the narration's
    `retakes.json`, beside the voice and model that drifted.
    """
    names = list(dict.fromkeys(getattr(args, "retake", None) or []))
    reason = (getattr(args, "retake_reason", None) or "").strip()
    if not names:
        return prepare(args)
    if not reason:
        raise ValueError(
            "--retake needs --retake-reason: what was wrong with the take, so "
            "the ledger says why"
        )
    from urdido.sentences import line_of

    lines = {line_of(name) for name in names}
    if args.take and lines - set(args.take):
        raise ValueError("retaken takes must be part of this plan's selection")
    if args.execute and lines - set(args.authorize_take or []):
        raise ValueError(
            "an executed retake buys the take again: add --authorize-take for "
            "each --retake"
        )
    build = Build(
        Path(args.declaration),
        SimpleNamespace(
            language=args.language, plan=True, cards=False, voice_only=True
        ),
    )
    script = build.load(build.decl["narration"]["script"])
    takes = Takes(script, build.path(build.decl["narration"]["takes"]))
    if any(takes.text_of(name, args.language) is None for name in names):
        raise ValueError(
            "retake known narration takes, or a sentence a by_sentence line "
            "has (chapter-2.s3)"
        )
    # UR83: a by_sentence line is retaken as every sentence of it; a sentence, alone.
    names = bought_as(takes, names, args.language)
    root = Path(args.root).resolve() if args.root else build.here
    audios = {name: Path(takes.source_file(args.language, name)) for name in names}
    for name, audio in audios.items():
        if not audio.exists():
            raise ValueError(
                f"{name}: no take to buy again; a missing take is planned "
                "without --retake"
            )
    before = {name: replaced_by(root, audio) for name, audio in audios.items()}
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    report = None
    try:
        report = prepare(args, retake=names, reason=reason)
    finally:
        bought = {
            name: after
            for name, audio in audios.items()
            if (after := replaced_by(root, audio)) is not None and after != before[name]
        }
        ledger = Path(takes.folder) / "retakes.json"
        if bought:
            entries = json.loads(ledger.read_text("utf-8")) if ledger.exists() else []
            for name, old in bought.items():
                kept = [
                    old,
                    Path(str(old) + ".prov.json"),
                    old.with_suffix(".words.json"),
                ]
                entries.append(
                    {
                        "take": name,
                        "language": args.language,
                        "reason": reason,
                        "at": stamp,
                        "voice": script["voice"],
                        "model": script["model"],
                        "set_aside": [
                            f.resolve().relative_to(ledger.parent.resolve()).as_posix()
                            for f in kept
                            if f.exists()
                        ],
                    }
                )
            ledger.write_text(
                json.dumps(entries, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        if report is not None:
            report["retakes"] = [
                {
                    "take": name,
                    "reason": reason,
                    "status": "bought"
                    if name in bought
                    else "planned"
                    if not args.execute
                    else "restored",
                }
                for name in names
            ]
    return report


def approved(args):
    """Record the takes the owner heard and approved (UR89): each sentence's range and
    rate go into the narration's `approved.json` under the voice that read it, and from
    `prosody.ENOUGH` sentences on, that voice's takes are held to the ranges approved
    rather than to the script's typed `prosody` bounds. A take is approved as it is now:
    current, with its word times, and nothing the hearing refused."""
    build = Build(
        Path(args.declaration),
        SimpleNamespace(
            language=args.language, plan=True, cards=False, voice_only=True
        ),
    )
    script = build.load(build.decl["narration"]["script"])
    takes = Takes(script, build.path(build.decl["narration"]["takes"]))
    entries = []
    for name in dict.fromkeys(args.approve):
        if name not in takes.lines:
            raise ValueError(f"approve names {name}, which the script has no line for")
        line = takes.lines[name][args.language]
        audio = Path(takes.source_file(args.language, name))
        if not takes.current(str(audio), args.language, line):
            raise ValueError(
                f"{name}: the take is missing or no longer reads its line; buy "
                "it before approving it"
            )
        try:
            words = keywords.word_record(audio)
        except (RecordingRefused, ValueError, KeyError, OSError) as exc:
            raise ValueError(
                f"{name}: no word times for the take; run urdido words first"
            ) from exc
        said = heard.compare(
            line,
            words,
            script.get("pronounce", {}).get(args.language, {}),
            script.get("lexicon"),
            heard.level(script, args.language),
        )
        if said.get("refused"):
            raise ValueError(
                f"{name}: the take mishears {said['refused'][0].get('word')}; "
                "retake it rather than approve it"
            )
        entries.append(
            {
                "take": name,
                "language": args.language,
                "voice": takes.voice_of(name)["voice"],
                "sha256": file_hash(audio),
                "at": datetime.now(UTC).isoformat(),
                "sentences": [
                    {
                        key: row[key]
                        for key in ("sentence", "range", "rate", "end", "fall", "pace")
                    }
                    for row in prosody.each(line, words, str(audio))
                ],
            }
        )
    for entry in entries:
        prosody.approve(takes.folder, entry)
    for voice in dict.fromkeys(entry["voice"] for entry in entries):
        learned = prosody.profile(takes.folder, voice)
        print(
            f"approved for {voice}: "
            + (
                f"range from {learned['min_range']:g} semitones, rate up to "
                f"{learned['max_rate']:g} syllables a second, from "
                f"{learned['sentences']} sentences"
                if learned
                else f"fewer than {prosody.ENOUGH} sentences; the script's bounds "
                "still hold"
            )
        )
    return entries


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("declaration", type=Path)
    parser.add_argument("--language", required=True)
    parser.add_argument("--take", action="append")
    parser.add_argument(
        "--authorize-take",
        action="append",
        help="explicitly allow generation/transcription of this take",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="prepare authorized takes; default only plans with no paid calls",
    )
    parser.add_argument(
        "--max-cost",
        type=float,
        help="maximum combined estimate in the quoted service unit",
    )
    parser.add_argument(
        "--root",
        type=Path,
        help="Polyweave project root; defaults to the video's folder",
    )
    parser.add_argument(
        "--service", help="the project's configured narration service profile"
    )
    parser.add_argument(
        "--retake",
        action="append",
        help="buy this take again although its text is unchanged (a wrong accent, "
        "say); "
        "<line>.s<k> buys one sentence of a by_sentence line",
    )
    parser.add_argument(
        "--retake-reason",
        help="what was wrong with the retaken takes, kept in retakes.json",
    )
    parser.add_argument(
        "--approve",
        action="append",
        help="record this take as one the owner heard and approved; its voice's "
        "prosody profile learns from it",
    )
    args = parser.parse_args(argv)
    if args.approve:
        approved(args)
        return 0
    retaken(args)
    return 0
