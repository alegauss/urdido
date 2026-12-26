"""A video's narration takes, read as `video-maker/narration/takes.mjs` reads them
(VM7).

The script names every line (the opening, each chapter's line over its action and the
one about its result, the closing), a take lives at `<dir>/<language>/<name>.mp3`, and
it is current when its provenance (`<take>.prov.json`) records the same spoken text,
voice and model. Buying takes stays in JS (`narration/buy.mjs`); the assembly only reads
them.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

from urdido import media
from urdido.heard import EXACTNESS


@dataclass(frozen=True)
class Take:
    language: str
    file: str
    length: float
    text: str


def stretched(source: str, tempo: float) -> str:
    """The take `tempo` times as fast, pitch kept, with its word times scaled to match
    (VM72).

    eleven_v3 ignores the `speed` delivery setting, so a faster narration is made from
    the bought take: `<language>/tempo-<t>/<name>.mp3` beside it, rebuilt whenever the
    take changes. Its `.words.json` comes from the take's own transcript divided by the
    tempo and is keyed to the stretched file's hash, so no second transcription is
    bought. Without a current transcript of the take, the stretched one is left without
    words and the build says so as it always does.
    """
    import subprocess

    from urdido.cache import file_hash

    source_path = os.path.abspath(source)
    folder = os.path.join(os.path.dirname(source_path), f"tempo-{tempo:g}")
    name = os.path.splitext(os.path.basename(source_path))[0]
    out = os.path.join(folder, f"{name}.mp3")
    record = os.path.join(folder, f"{name}.mp3.tempo.json")
    source_hash = file_hash(source_path)
    try:
        with open(record, encoding="utf-8") as f:
            fresh = json.load(f) == {
                "source_sha256": source_hash,
                "tempo": tempo,
            } and os.path.exists(out)
    except (OSError, ValueError):
        fresh = False
    if not fresh:
        os.makedirs(folder, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                source_path,
                "-filter:a",
                f"atempo={tempo}",
                "-c:a",
                "libmp3lame",
                "-q:a",
                "2",
                out,
            ],
            check=True,
        )
        with open(record, "w", encoding="utf-8") as f:
            json.dump({"source_sha256": source_hash, "tempo": tempo}, f)
    words_in = os.path.splitext(source_path)[0] + ".words.json"
    words_out = os.path.splitext(out)[0] + ".words.json"
    try:
        with open(words_in, encoding="utf-8-sig") as f:
            heard = json.load(f)
    except (OSError, ValueError):
        return out
    if heard.get("sha256") == source_hash:
        scaled = {
            **heard,
            "sha256": file_hash(out),
            "tempo": tempo,
            "source_sha256": source_hash,
            "words": [
                {
                    **w,
                    "start": round(w["start"] / tempo, 3),
                    "end": round(w["end"] / tempo, 3),
                }
                for w in heard["words"]
            ],
        }
        with open(words_out, "w", encoding="utf-8") as f:
            json.dump(scaled, f, ensure_ascii=False, indent=2)
            f.write("\n")
    return out


def recorded(file: str) -> dict:
    """What made a take, as its record says (UR75): the service, the model or engine,
    its licence and whether it allows a channel that earns (None where unsaid). A
    stretched copy (VM72) answers for the take it was made from."""
    folder = os.path.dirname(file)
    if os.path.basename(folder).startswith("tempo-"):
        file = os.path.join(os.path.dirname(folder), os.path.basename(file))
    try:
        with open(f"{file}.prov.json", encoding="utf-8-sig") as f:
            prov = json.load(f)
    except (OSError, ValueError):
        return {}
    engine = prov.get("engine") or {}
    return {
        "service": prov.get("service") or engine.get("name"),
        "model": engine.get("model"),
        "licence": engine.get("licence") or engine.get("plan"),
        "commercial": engine.get("commercial"),
    }


def refuse_licences(data: Mapping, commercial: bool | None) -> None:
    """UR75: on a channel that earns (`[narration] commercial = true`), a placed take
    whose record says its voice is non-commercial (OmniVoice's CC-BY-NC) is refused."""
    if not commercial:
        return
    from urdido.errors import Refused
    from urdido.overlaps import placed_takes

    for takes in placed_takes(dict(data)).values():
        for take in takes:
            said = recorded(take["file"])
            if said.get("commercial") is False:
                raise Refused(
                    f"{take['file']}: read by {said.get('service')} "
                    f"({said.get('model')}) under {said.get('licence') or 'a licence'} "
                    "that forbids a channel that earns, and [narration] commercial is "
                    "true; buy it again on a commercial engine"
                )


#: The delivery settings a speaker (or the script) may set, and the provider's names.
DELIVERY = {
    "stability": "stability",
    "similarity": "similarity_boost",
    "style": "style",
    "speed": "speed",
}

#: UR113: how a voice is directed. `seed` (a whole number) reads an unchanged line the
#: same way twice; `direct = "instruct"` sends a line's direction beside its text, as
#: VoiceStudio takes it, and `question` is the instruction a question is read with.
DIRECTED = ("seed", "direct", "question")

#: The seeds retakes stepped to, per `<language>/<take>`, beside the takes (UR113).
SEEDS = "seeds.json"


def _seeds(file: str) -> dict:
    try:
        with open(file, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _check_say(script: Mapping, lines: Mapping) -> None:
    """UR120: `say` respells whole lines the script has, a text per language, and never
    a by_sentence line, whose sentences are cut from its written text."""
    for line, texts in (script.get("say") or {}).items():
        if line not in lines:
            raise ValueError(f"say names {line}, which the script has no line for")
        if line in (script.get("by_sentence") or []):
            raise ValueError(
                f"say respells {line}, which is bought by_sentence; respell its "
                "words with pronounce instead"
            )
        if not isinstance(texts, Mapping) or not all(
            isinstance(t, str) for t in texts.values()
        ):
            raise ValueError(
                f"say gives {line} a {type(texts).__name__}; give it a text "
                "per language"
            )


def _check_given(script: Mapping, lines: Mapping) -> None:
    """UR124: `given` names, per line and language, a take file urdido did not buy;
    never for a by_sentence line, whose take is joined from sentence takes urdido
    buys."""
    for line, files in (script.get("given") or {}).items():
        if line not in lines:
            raise ValueError(f"given names {line}, which the script has no line for")
        if line in (script.get("by_sentence") or []):
            raise ValueError(f"given gives {line} a file, but it is bought by_sentence")
        if not isinstance(files, Mapping) or not all(
            isinstance(f, str) for f in files.values()
        ):
            raise ValueError(
                f"given gives {line} a {type(files).__name__}; give it a file "
                "per language"
            )


#: UR130: what a narrated build says of a line with no current take, in every kind.
TAKE_MISSING = (
    "buy it with `urdido prepare`, or declare `[video] silent` for a video with no "
    "narration"
)


def missing_takes(takes: Takes, language: str) -> list[str]:
    """The lines with words in `language` and no current take of them (UR130)."""
    return [
        name
        for name, text in takes.lines.items()
        if ((text or {}).get(language) or "").strip()
        and not takes.takes(name, [language])
    ]


class Silence:
    """UR125: a silent video's takes: it has no line, so no take is placed."""

    lines: dict = {}

    def takes(self, name: str, languages: list[str], current_language=None) -> list:
        return []


#: UR121: the name a script gives a line in `lines`, which is its take file's stem.
LINE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


class Takes:
    """A script's takes. A line is read by the script's `voice` and `model`, or by the
    speaker `read_by` names for it (UR80): `"speakers": {"tuki": {"voice": ..., "model":
    ..., "style": ...}}`, `"read_by": {"chapter-2-result": "tuki"}`. A speaker's keys
    fall back to the script's, and a take is current only in its own line's voice."""

    def __init__(self, script: Mapping, folder: str, tempo: float = 1.0):
        self.script = script
        self.folder = folder
        self.tempo = float(tempo)
        if not 0.5 <= self.tempo <= 2.0:
            raise ValueError(f"narration tempo {tempo} is outside 0.5-2.0")
        self.lines: dict[str, Mapping[str, str]] = {}
        if "intro" in script:
            self.lines["intro"] = script["intro"]
        for n, chapter in (script.get("chapters") or {}).items():
            self.lines[f"chapter-{n}"] = chapter["card"]
            self.lines[f"chapter-{n}-result"] = chapter["result"]
        if "outro" in script:
            self.lines["outro"] = script["outro"]
        # UR121: lines the script names itself, in its order, after the named ones.
        for name, text in (script.get("lines") or {}).items():
            if not LINE_NAME.fullmatch(name):
                raise ValueError(
                    f"lines names {name!r}; a line's name is letters, digits, - and _, "
                    "as its take file is named"
                )
            if name in self.lines:
                raise ValueError(
                    f"lines names {name}, which the script already reads as a line"
                )
            self.lines[name] = text
        if not self.lines:
            raise ValueError(
                "the script has no line: give it lines, or intro, chapters and outro"
            )
        speakers = script.get("speakers") or {}
        for line, who in (script.get("read_by") or {}).items():
            if line not in self.lines:
                raise ValueError(
                    f"read_by names {line}, which the script has no line for"
                )
            if who not in speakers:
                raise ValueError(
                    f"read_by gives {line} to {who}, whom speakers does not declare "
                    f"({', '.join(speakers) or 'none'})"
                )
        for line in script.get("by_sentence") or []:
            if line not in self.lines:
                raise ValueError(
                    f"by_sentence names {line}, which the script has no line for"
                )
        _check_say(script, self.lines)
        _check_given(script, self.lines)
        self._given = {
            os.path.normcase(os.path.abspath(self.given_file(language, line)))
            for line, files in (script.get("given") or {}).items()
            for language in files
        }
        if script.get("exactness") not in (None, *EXACTNESS):
            raise ValueError(
                f'the script has exactness = {script["exactness"]!r}; say "natural" '
                'or "exact"'
            )
        for where, voice in [
            ("the script", script),
            *((f"speaker {k}", v) for k, v in speakers.items()),
        ]:
            seed = voice.get("seed")
            if seed is not None and (
                isinstance(seed, bool) or not isinstance(seed, int) or seed < 0
            ):
                raise ValueError(
                    f"{where} has seed = {seed!r}, not a whole number from 0"
                )
            if voice.get("direct") not in (None, "bracket", "instruct"):
                raise ValueError(
                    f'{where} has direct = {voice["direct"]!r}; say "bracket" '
                    'or "instruct"'
                )

    def text_of(self, name: str, language: str) -> str | None:
        """A take's text: its line's, or for a sentence take (`chapter-2.s3`, UR83) that
        sentence of its line; None where the line or the sentence is not there."""
        from urdido.sentences import line_of, part_index, units

        line = line_of(name)
        text = (self.lines.get(line) or {}).get(language)
        if text is None or name == line:
            return text
        found = dict(units(self.script, line, text))
        return found.get(name) if part_index(name) else None

    def parts(self, file: str, language: str, text: str) -> list[tuple[str, str, str]]:
        """A by_sentence line's sentence takes beside its take `file`: key, file,
        text."""
        from urdido.sentences import units

        line = os.path.splitext(os.path.basename(file))[0]
        folder = os.path.dirname(file)
        return [
            (key, os.path.join(folder, f"{key}.mp3"), said)
            for key, said in units(self.script, line, text)
        ]

    def breath(self) -> float:
        """The silence between a by_sentence line's sentences (UR83)."""
        from urdido.sentences import BREATH

        return float(self.script.get("breath", BREATH))

    def speaker_of(self, name: str) -> str | None:
        """Who reads a line: the speaker `read_by` names, or None for the script's
        voice."""
        return (self.script.get("read_by") or {}).get(name)

    def voice_of(self, name: str) -> dict:
        """The voice, model and delivery a line is read with: the line's own `delivery`
        (UR83), then its speaker's, each key falling back to the script's."""
        from urdido.sentences import line_of

        name = line_of(name)  # a sentence take is read as its line is (UR83)
        own = (self.script.get("speakers") or {}).get(self.speaker_of(name)) or {}
        line = (self.script.get("delivery") or {}).get(name) or {}
        keys = ("voice", "model", *DELIVERY, *DIRECTED)
        return {key: line.get(key, own.get(key, self.script.get(key))) for key in keys}

    def reference_of(self, name: str) -> str | None:
        """The recording of the person a line's voice was cloned from (UR141): its
        speaker's, and the script's only for a line the script's own voice reads."""
        who = self.speaker_of(name)
        own = (self.script.get("speakers") or {}).get(who) if who else self.script
        return (own or {}).get("reference")

    def instructs(self, name: str) -> bool:
        """Whether a line's voice takes its direction as an instruction beside the text
        (`direct = "instruct"`, UR113) rather than bracketed inside it."""
        return self.voice_of(name)["direct"] == "instruct"

    def instruct(self, name: str, text: str | None) -> str | None:
        """The instruction a take is read with on a voice that takes one (UR113): its
        line's `directions` entry, else its voice's `question` where the take asks
        one."""
        from urdido.sentences import line_of

        if not self.instructs(name):
            return None
        direction = (self.script.get("directions") or {}).get(line_of(name))
        if direction:
            return direction
        question = self.voice_of(name)["question"]
        return question if question and (text or "").rstrip().endswith("?") else None

    def seeds_file(self) -> str:
        return os.path.join(self.folder, SEEDS)

    def seed_of(self, name: str, language: str | None) -> int | None:
        """The seed a take is read with (UR113): its voice's declared `seed`, or the one
        a retake stepped to from it and `seeds.json` kept; None where none is
        declared."""
        base = self.voice_of(name)["seed"]
        if base is None:
            return None
        kept = _seeds(self.seeds_file()).get(f"{language}/{name}") or {}
        return int(kept["seed"]) if kept.get("base") == base else int(base)

    def keep_seed(self, name: str, language: str, seed: int | None) -> None:
        """Record the seed a take that passed was read with, beside its declared one."""
        base = self.voice_of(name)["seed"]
        file = self.seeds_file()
        seeds = _seeds(file)
        key = f"{language}/{name}"
        if base is None or seed is None or seed == base:
            if seeds.pop(key, None) is None:
                return
        else:
            seeds[key] = {"base": base, "seed": seed}
        os.makedirs(self.folder, exist_ok=True)
        with open(file, "w", encoding="utf-8") as f:
            f.write(json.dumps(dict(sorted(seeds.items())), indent=2) + "\n")

    def say_of(self, name: str, language: str | None) -> str | None:
        """UR120: the text a line is read as, where the script's `say` gives one in this
        language, apart from the written text it is heard and captioned against."""
        return ((self.script.get("say") or {}).get(name) or {}).get(language)

    def sent(
        self, name: str, language: str | None, text: str, say_in: str | None = None
    ) -> str:
        """What the voice reads for a take: its line's `say` text (UR120) where there is
        one, else its written text, with each `pronounce` word spelled as it sounds.
        `say_in` names the language `say` is read in when `language` is None."""
        respelled = self.say_of(name, say_in or language)
        return self.spoken(language, respelled if respelled is not None else text)

    def said(
        self, name: str, language: str | None, text: str, say_in: str | None = None
    ) -> str:
        """What the voice is given for a line: what it reads (`sent`), after the line's
        `directions` entry as a bracketed voice direction (UR83), which the opening
        gate and the captions read as no words. A voice that takes an instruction is
        given the direction beside the text instead (UR113)."""
        from urdido.sentences import line_of

        direction = (self.script.get("directions") or {}).get(line_of(name))
        spoken = self.sent(name, language, text, say_in)
        if self.instructs(name):
            return spoken
        return f"[{direction}] {spoken}" if direction else spoken

    def spoken(self, language: str | None, text: str) -> str:
        """What the voice says: each word of `pronounce` spelled as it sounds. A key is
        matched where no letter or digit touches it, so one ending in a symbol (`91%`)
        is swapped too (UR120)."""
        said = text
        for word, sound in (
            self.script.get("pronounce", {}).get(language) or {}
        ).items():
            said = re.sub(
                rf"(?<!\w){re.escape(word)}(?!\w)", lambda _, sound=sound: sound, said
            )
        return said

    def given_file(self, language: str | None, name: str) -> str | None:
        """UR124: the take file the script's `given` names for a line in a language (a
        path from the takes folder, or absolute), which urdido never buys; else None."""
        file = ((self.script.get("given") or {}).get(name) or {}).get(language)
        return (
            None if file is None else os.path.normpath(os.path.join(self.folder, file))
        )

    def is_given(self, file: str) -> bool:
        """Whether a take file is one the script gives rather than one urdido bought."""
        return os.path.normcase(os.path.abspath(file)) in self._given

    def source_file(self, language: str, name: str) -> str:
        """The take as bought, whatever the tempo, or the file `given` names (UR124)."""
        given = self.given_file(language, name)
        if given is not None:
            return given
        return os.path.join(self.folder, language, f"{name}.mp3")

    def take_file(self, language: str, name: str) -> str:
        """The take the video hears: the bought one, or at a tempo its stretched copy
        (VM72). A given take (UR124) is heard as it was given, never stretched."""
        source = self.source_file(language, name)
        if self.tempo == 1.0 or not os.path.exists(source) or self.is_given(source):
            return source
        return stretched(source, self.tempo)

    def current(self, file: str, language: str | None, text: str | None) -> bool:
        if self.is_given(file):
            # UR124: a given take has no record of urdido's; it is the line's while it
            # is there, and the hearing (`urdido words`, the checks) holds it to the
            # text.
            return text is not None and os.path.exists(file)
        folder = os.path.dirname(file)
        if os.path.basename(folder).startswith("tempo-"):
            # A stretched copy is current when the take it was made from is (VM72).
            file = os.path.join(os.path.dirname(folder), os.path.basename(file))
        from urdido import sentences

        line = os.path.splitext(os.path.basename(file))[0]
        if text is not None and sentences.by_sentence(self.script, line):
            # UR83: a line bought by sentence is current while each sentence take is and
            # its take is the join of them, at the script's breath.
            from pathlib import Path

            parts = self.parts(file, language, text)
            return all(
                self.current(part, language, said) for _, part, said in parts
            ) and sentences.joined(
                file, [Path(part) for _, part, _ in parts], self.breath()
            )
        record = f"{file}.prov.json"
        if text is None or not (os.path.exists(file) and os.path.exists(record)):
            return False
        with open(record, encoding="utf-8-sig") as f:
            prov = json.load(f)
        recorded_hash = (prov.get("artefact") or {}).get("sha256")
        if recorded_hash:
            from urdido.cache import file_hash

            if recorded_hash != file_hash(file):
                return False
        name = os.path.splitext(os.path.basename(file))[0]
        said_by = self.voice_of(name)
        for key, field in DELIVERY.items():
            if said_by[key] is not None and (prov.get("details") or {}).get(
                "delivery", {}
            ).get(field) != float(said_by[key]):
                return False
        # UR113: a take is current under the seed and instruction it was read with.
        directed = (prov.get("details") or {}).get("take") or {}
        seed = self.seed_of(name, os.path.basename(os.path.dirname(file)))
        if seed is not None and directed.get("seed") != seed:
            return False
        if self.instructs(name) and directed.get("instruct") != self.instruct(
            name, text
        ):
            return False
        return (
            str(prov.get("prompt", "")).strip()
            == self.said(
                name, language, text, os.path.basename(os.path.dirname(file))
            ).strip()
            and (prov.get("details") or {}).get("voice") == said_by["voice"]
            and (prov.get("engine") or {}).get("model") == said_by["model"]
        )

    def takes(
        self, name: str, languages: list[str], current_language=None
    ) -> list[Take]:
        """A line's current takes, in the given languages, with their lengths.

        `current_language` is what story-video.mjs passes to `current()`: None, so no
        pronunciation map applies (its narration has none)."""
        out = []
        for language in languages:
            file = self.take_file(language, name)
            text = (self.lines.get(name) or {}).get(language)
            if self.current(file, current_language, text):
                out.append(Take(language, file, media.seconds(file), text))
        return out
