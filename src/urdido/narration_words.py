"""A take's word times, written beside it and bound to its hash (UR26).

    urdido words <video.toml> --language pt-BR

Every take of the script is transcribed once: `<take>.words.json` holds the words with
their times, the take's SHA-256 and the service that heard them, and is rewritten only
when the take changes. Callers read that record, never a transcriber. The transcriber is
a seam: anything `(name, audio, language) -> words` (ElevenLabs Scribe today,
`urdido.providers.scribe`; PW703 tracks a provider one). The language is the
declaration's, never a default.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from pathlib import Path

from urdido.narration import Takes

#: UR66: the declaration a build or a check is reading, so a refusal over a take's word
#: times spells the command that fixes it for that declaration.
DECLARATION: ContextVar[str | None] = ContextVar("urdido_declaration", default=None)
#: UR133: the language that build or command is working in. A given take (UR124) can
#: lie in any folder, so its folder's name is not a language.
LANGUAGE: ContextVar[str | None] = ContextVar("urdido_language", default=None)


def command(
    take: Path, declaration: str | None = None, language: str | None = None
) -> str:
    """The command that writes a take's word times: `urdido words <video.toml>
    --language <l>`. The language is the one passed, else the one the running build
    works in; only a caller with neither (a library call outside a build) falls back
    to the take's folder, which is the language for a bought take
    (`<takes>/<l>/<name>`)."""
    declared = declaration or DECLARATION.get() or "<video.toml>"
    spoken = language or LANGUAGE.get() or Path(take).parent.name
    return f"urdido words {declared} --language {spoken}"


def unheard(decl: dict, resolve, declaration: str) -> list[str]:
    """UR66: each bought take of a declared language whose word times are missing or
    belong to an earlier take, with the command that writes them. A take not bought yet
    is `urdido prepare`'s to plan, not listed here."""
    import json as _json

    from urdido.cache import file_hash

    narration = decl.get("narration") or {}
    if not isinstance(narration.get("script"), str) or not isinstance(
        narration.get("takes"), str
    ):
        return []
    try:
        script = _json.loads(
            Path(resolve(narration["script"])).read_text(encoding="utf-8-sig")
        )
        takes = Takes(script, str(resolve(narration["takes"])))
    except (OSError, ValueError, KeyError, TypeError):
        return []  # the side-file check names a script it cannot read
    found = []
    for language in (decl.get("video") or {}).get("languages") or {}:
        for name, texts in takes.lines.items():
            if not isinstance((texts or {}).get(language), str):
                continue
            take = Path(takes.take_file(language, name))
            if not take.is_file():
                continue
            record = take.with_suffix(".words.json")
            if not record.is_file():
                why = "no word times"
            else:
                try:
                    bound = _json.loads(record.read_text(encoding="utf-8-sig")).get(
                        "sha256"
                    )
                except (OSError, ValueError):
                    bound = None
                if bound == file_hash(take):
                    continue
                why = "word times of an earlier take"
            hint = (
                f"{language}/{take.name}: {why}; run "
                f"{command(take, declaration, language)}"
            )
            if takes.is_given(str(take)):
                # UR133: a given take may lie in a folder the consumer owns; say so.
                hint += f" (it writes {record} beside the given take)"
            found.append(hint)
    return found


def second_opinion(file: Path, compare, hear) -> dict | None:
    """Hear a take again with another transcriber where the first faults it (UR150).

    `compare(words)` finds a transcript's faults against the line and `hear()` answers
    the second transcript. The record keeps the one with the fewer faults, and under
    `second` the words both lost: those no transcriber excuses. None where the first
    found nothing wrong, or this take already had its second hearing."""
    from urdido.keywords import validate_words

    record = file.with_suffix(".words.json")
    kept = json.loads(record.read_text(encoding="utf-8-sig"))
    if "second" in kept:
        return None

    def faults(found: dict) -> tuple[int, int]:
        return len(found["refused"]), len(found["missing"]) + len(found["added"])

    def lost(found: dict) -> list[str]:
        return [row["word"] for row in [*found["refused"], *found["missing"]]]

    first = compare(kept["words"])
    if not any(faults(first)):
        return None
    words = validate_words(hear(), file.stem)
    other = compare(words)
    better = faults(other) < faults(first)
    again = lost(other)
    kept["second"] = {
        "kept": better,
        "faults": [sum(faults(first)), sum(faults(other))],
        "both": [word for word in lost(first) if word in again],
    }
    if better:
        kept["words"] = words
    fresh = record.with_name(record.name + ".tmp")
    fresh.write_text(
        json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    os.replace(fresh, record)
    return kept["second"]


def transcribe(
    file: Path,
    language: str,
    *,
    transcriber=None,
    base_url="https://api.elevenlabs.io",
    key_env="ELEVENLABS_API_KEY",
) -> str:
    """Write `file`'s word record, unless a current one is there already."""
    from urdido.keywords import validate_words, word_record
    from urdido.sources.model import RecordingRefused

    if not language:
        raise ValueError(
            f"{file.stem}: transcription needs the take's declared language"
        )
    body = file.read_bytes()
    sha = hashlib.sha256(body).hexdigest()
    record = file.with_suffix(".words.json")
    try:
        word_record(file)
        return f"current {file.stem}"
    except (RecordingRefused, ValueError, KeyError):
        pass
    if transcriber is None:
        from urdido.providers.scribe import Scribe

        transcriber = Scribe(base_url=base_url, key_env=key_env)
    words = transcriber(file.name, body, language)
    if not words:
        raise RuntimeError(f"{file}: transcription returned no timed words")
    validate_words(words, file.stem)
    if hashlib.sha256(file.read_bytes()).hexdigest() != sha:
        raise RuntimeError(
            f"{file}: audio changed during transcription; result was not saved"
        )
    service = getattr(transcriber, "service", type(transcriber).__name__)
    descriptor, path = tempfile.mkstemp(
        prefix=record.name + ".", suffix=".tmp", dir=record.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
            json.dump(
                {"sha256": sha, "service": service, "words": words},
                stream,
                ensure_ascii=False,
                indent=2,
            )
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(path, record)
    finally:
        Path(path).unlink(missing_ok=True)
    return f"transcribed {file.stem}: {len(words)} words"


def main(argv: list[str] | None = None, transcriber=None) -> int:
    parser = argparse.ArgumentParser(
        prog="urdido words",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("declaration", type=Path, help="the video's .toml")
    parser.add_argument(
        "--language",
        required=True,
        help="the narration's language, as the declaration names it",
    )
    args = parser.parse_args(argv)
    from types import SimpleNamespace

    from urdido.build import Build

    build = Build(
        args.declaration,
        SimpleNamespace(language=args.language, plan=True, cards=False),
    )
    service_language = build.decl["video"]["languages"][args.language]
    takes = Takes(
        build.load(build.decl["narration"]["script"]),
        build.path(build.decl["narration"]["takes"]),
    )
    files = [Path(takes.take_file(args.language, name)) for name in takes.lines]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for message in pool.map(
            lambda file: transcribe(file, service_language, transcriber=transcriber),
            files,
        ):
            print(message, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
