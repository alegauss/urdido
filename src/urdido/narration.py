"""A video's narration takes, read as `video-maker/narration/takes.mjs` reads them (VM7).

The script names every line (the opening, each chapter's line over its action and the one about
its result, the closing), a take lives at `<dir>/<language>/<name>.mp3`, and it is current when
its provenance (`<take>.prov.json`) records the same spoken text, voice and model. Buying takes
stays in JS (`narration/buy.mjs`); the assembly only reads them.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

from urdido import media


@dataclass(frozen=True)
class Take:
    language: str
    file: str
    length: float
    text: str


def stretched(source: str, tempo: float) -> str:
    """The take `tempo` times as fast, pitch kept, with its word times scaled to match (VM72).

    eleven_v3 ignores the `speed` delivery setting, so a faster narration is made from the
    bought take: `<language>/tempo-<t>/<name>.mp3` beside it, rebuilt whenever the take changes.
    Its `.words.json` comes from the take's own transcript divided by the tempo and is keyed to
    the stretched file's hash, so no second transcription is bought. Without a current transcript
    of the take, the stretched one is left without words and the build says so as it always does.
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
            fresh = json.load(f) == {"source_sha256": source_hash, "tempo": tempo} and os.path.exists(out)
    except (OSError, ValueError):
        fresh = False
    if not fresh:
        os.makedirs(folder, exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", source_path, "-filter:a", f"atempo={tempo}",
                        "-c:a", "libmp3lame", "-q:a", "2", out], check=True)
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
        scaled = {**heard, "sha256": file_hash(out), "tempo": tempo, "source_sha256": source_hash,
                  "words": [{**w, "start": round(w["start"] / tempo, 3), "end": round(w["end"] / tempo, 3)}
                            for w in heard["words"]]}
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
DELIVERY = {"stability": "stability", "similarity": "similarity_boost", "style": "style",
            "speed": "speed"}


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
        self.lines: dict[str, Mapping[str, str]] = {"intro": script["intro"]}
        for n, chapter in script["chapters"].items():
            self.lines[f"chapter-{n}"] = chapter["card"]
            self.lines[f"chapter-{n}-result"] = chapter["result"]
        self.lines["outro"] = script["outro"]
        speakers = script.get("speakers") or {}
        for line, who in (script.get("read_by") or {}).items():
            if line not in self.lines:
                raise ValueError(f"read_by names {line}, which the script has no line for")
            if who not in speakers:
                raise ValueError(
                    f"read_by gives {line} to {who}, whom speakers does not declare "
                    f"({', '.join(speakers) or 'none'})"
                )
        for line in script.get("by_sentence") or []:
            if line not in self.lines:
                raise ValueError(f"by_sentence names {line}, which the script has no line for")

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
        """A by_sentence line's sentence takes beside its take `file`: key, file, text."""
        from urdido.sentences import units

        line = os.path.splitext(os.path.basename(file))[0]
        folder = os.path.dirname(file)
        return [(key, os.path.join(folder, f"{key}.mp3"), said)
                for key, said in units(self.script, line, text)]

    def breath(self) -> float:
        """The silence between a by_sentence line's sentences (UR83)."""
        from urdido.sentences import BREATH

        return float(self.script.get("breath", BREATH))

    def speaker_of(self, name: str) -> str | None:
        """Who reads a line: the speaker `read_by` names, or None for the script's voice."""
        return (self.script.get("read_by") or {}).get(name)

    def voice_of(self, name: str) -> dict:
        """The voice, model and delivery a line is read with: the line's own `delivery`
        (UR83), then its speaker's, each key falling back to the script's."""
        from urdido.sentences import line_of

        name = line_of(name)  # a sentence take is read as its line is (UR83)
        own = (self.script.get("speakers") or {}).get(self.speaker_of(name)) or {}
        line = (self.script.get("delivery") or {}).get(name) or {}
        keys = ("voice", "model", *DELIVERY)
        return {key: line.get(key, own.get(key, self.script.get(key))) for key in keys}

    def said(self, name: str, language: str | None, text: str) -> str:
        """What the voice is given for a line: its text as it sounds, after the line's
        `directions` entry as a bracketed voice direction (UR83), which the opening
        gate and the captions read as no words."""
        from urdido.sentences import line_of

        direction = (self.script.get("directions") or {}).get(line_of(name))
        spoken = self.spoken(language, text)
        return f"[{direction}] {spoken}" if direction else spoken

    def spoken(self, language: str | None, text: str) -> str:
        """What the voice says: each word of `pronounce` spelled as it sounds."""
        said = text
        for word, sound in (self.script.get("pronounce", {}).get(language) or {}).items():
            said = re.sub(rf"\b{re.escape(word)}\b", lambda _, sound=sound: sound, said)
        return said

    def source_file(self, language: str, name: str) -> str:
        """The take as bought, whatever the tempo."""
        return os.path.join(self.folder, language, f"{name}.mp3")

    def take_file(self, language: str, name: str) -> str:
        """The take the video hears: the bought one, or at a tempo its stretched copy (VM72)."""
        source = self.source_file(language, name)
        if self.tempo == 1.0 or not os.path.exists(source):
            return source
        return stretched(source, self.tempo)

    def current(self, file: str, language: str | None, text: str | None) -> bool:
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
            return all(self.current(part, language, said) for _, part, said in parts) \
                and sentences.joined(file, [Path(part) for _, part, _ in parts],
                                     self.breath())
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
            if said_by[key] is not None and (prov.get("details") or {}).get("delivery", {}).get(field) != float(said_by[key]):
                return False
        return (
            str(prov.get("prompt", "")).strip() == self.said(name, language, text).strip()
            and (prov.get("details") or {}).get("voice") == said_by["voice"]
            and (prov.get("engine") or {}).get("model") == said_by["model"]
        )

    def takes(self, name: str, languages: list[str], current_language=None) -> list[Take]:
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
