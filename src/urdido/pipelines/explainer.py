"""The explainer pipeline: narration over Creative Commons shots (UR4).

Ported from the Japode videos' `bin/build.py`. Each line of the script plays over the
shots `[source] shots` declares for its take (`{"src": "<id>", "at": 12.0, "dur": 3,
"speed": 1.0, "box": [...]}`, a shot with no `dur` sharing what the fixed ones leave),
read from `<footage>/src/<id>.mp4`, or from a film of our own, `<kind>:<scene>`
(`<footage>/<kind>/<scene>.webm`, a terminal or a page). Each declared keyword pops in
when its take says it, found in the take's word times.

    [source]
    kind = "explainer"
    shots = "shots.json"
    footage = "footage"        # the default
    lead = 0.4                 # silence before the first line
    gap = 0.5                  # the breath after each line
    end = 4.5                  # the closing hold after the last line

`--plan` writes the plan (`<name>.<l>.plan.json`: segments, shots, callouts, length),
the same plan `urdido shorts` cuts from. A full build renders it: each shot fitted to
the frame (a film over a blurred copy of itself, panned slowly) and joined with hard
cuts; the title, the callouts and the closing card drawn in the styles `[source]
styles` names (a file of ASS `Style:` lines, `[source] fonts` their folder) with the
closing words from `[source.closing.<language>]`; the corner mark from `[mark]`; the
takes mixed over `[music] bed`, ducked as `[music]` says and at the `[audio]`
loudness (UR129); the narration's captions beside it as the `.srt`; and the result
measured as every build is.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

from urdido import media
from urdido.declaration import DEFAULTS, SHOT, held, setting
from urdido.errors import DeclarationError, Refused
from urdido.narration import Takes
from urdido.pipelines.finishing import Finishing

LEAD, GAP, END = (DEFAULTS["source"][key] for key in ("lead", "gap", "end"))


def lines(script: dict, language: str) -> list[tuple[str, str, int | None]]:
    """Every line in order: its take, its text, and the chapter it opens."""
    out = [("intro", script["intro"][language], None)]
    for n, chapter in script["chapters"].items():
        out.append((f"chapter-{n}", chapter["card"][language], int(n)))
        out.append((f"chapter-{n}-result", chapter["result"][language], None))
    out.append(("outro", script["outro"][language], None))
    return out


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return re.sub(
        r"[^a-z0-9]", "", "".join(c for c in text if not unicodedata.combining(c))
    )


def callouts(segments: list[dict], declared: dict, words_of) -> list[list]:
    """Each declared keyword when its take says it: `[at, until, show, definition]`.

    A keyword with `def` stays longer (5 s, else 2.8 s) and carries its definition; each
    holds until the next one. Words compare without spaces or hyphens ("write-ahead log"
    and "write ahead log" are one keyword)."""
    out = []
    for seg in segments:
        wanted = declared.get(seg["take"], [])
        if not wanted:
            continue
        tokens = [(fold(w["text"]), w["start"]) for w in words_of(seg)]
        found, k = [], 0
        for c in wanted:
            target = fold(c.get("hear", c["show"]))
            hit, end = None, k
            for i in range(k, len(tokens)):
                joined, j = "", i
                while j < len(tokens) and len(joined) < len(target):
                    joined += tokens[j][0]
                    j += 1
                if joined == target:
                    hit, end = i, j
                    break
            if hit is None:
                heard = c.get("hear", c["show"])
                raise Refused(f'{seg["take"]}: "{heard}" is not heard in the take')
            found.append(
                (seg["voice_at"] + tokens[hit][1], c["show"], c.get("def", ""))
            )
            k = end
        end_of_line = seg["voice_at"] + seg["voice"] + 0.3
        for j, (a, show, meaning) in enumerate(found):
            following = found[j + 1][0] - 0.08 if j + 1 < len(found) else end_of_line
            hold = 5.0 if meaning else 2.8
            out.append([round(a, 3), round(min(a + hold, following), 3), show, meaning])
    return out


def met(
    shot: dict,
    segment: dict,
    words_of,
    start: float,
    dur: float,
    speed: float,
    length: float,
) -> float:
    """UR84: the second a shot's footage starts at so its `moment` (seconds into the
    source) shows when its line says `word` (a word, or `{text, occurrence}`), solved
    from the take each plan, so a retake moves the shot with the word. A word outside
    the shot, or footage too short before or after the moment, is refused."""
    from urdido.keywords import matches

    spec = (
        shot["word"]
        if isinstance(shot.get("word"), dict)
        else {"text": shot.get("word")}
    )
    if not spec.get("text"):
        raise DeclarationError(
            f"{segment['take']}: shot {shot['src']} has a moment and no word"
        )
    words = words_of(segment)
    found = matches(words, spec["text"])
    nth = spec.get("occurrence", 1)
    if len(found) < nth or (len(found) > 1 and "occurrence" not in spec):
        raise DeclarationError(
            f"{segment['take']}: {spec['text']!r} is heard {len(found)} times; "
            "give the shot's word an occurrence"
        )
    said = segment["voice_at"] + words[found[nth - 1][0]]["start"]
    if not start <= said < start + dur:
        raise DeclarationError(
            f"{segment['take']}: {spec['text']!r} is said at {said:.2f} s, outside "
            "shot "
            f"{shot['src']} ({start:.2f} to {start + dur:.2f} s)"
        )
    begin = float(shot["moment"]) - (said - start) * speed
    if begin < 0:
        raise DeclarationError(
            f"{segment['take']}: shot {shot['src']} needs {-begin:.2f} s more footage "
            f"before its moment at {shot['moment']} s"
        )
    if begin + dur * speed > length + 1e-6:
        raise DeclarationError(
            f"{segment['take']}: shot {shot['src']} runs "
            f"{begin + dur * speed - length:.2f}"
            f" s past the end of its footage after the moment"
        )
    return begin


LIBRARY = "library:"


def located(s: dict, take: str, source_file, library) -> tuple[dict, Path, dict | None]:
    """The shot, the file it plays and, for a `library:<candidate>` shot, what the
    library bound it to (UR77): its approved candidate's accepted `range`, whose start
    is the shot's `at` where it names none."""
    if not s["src"].startswith(LIBRARY):
        return s, source_file(s["src"]), None
    if library is None:
        raise DeclarationError(
            f"{take}: shot {s['src']} names a library candidate, and [source] "
            "library names no library"
        )
    if not s.get("range"):
        raise DeclarationError(
            f"{take}: shot {s['src']} names no range; a library shot plays one of "
            "its candidate's accepted ranges"
        )
    bound = library(s["src"][len(LIBRARY) :], s["range"])
    if "at" not in s and "moment" not in s:
        s = {**s, "at": bound["start"]}
    return s, Path(bound["file"]), bound


def within(bound: dict | None, s: dict, take: str, begin: float, need: float) -> None:
    """A library shot plays inside the range its review accepted, or stops the plan."""
    if bound and (begin < bound["start"] - 1e-4 or begin + need > bound["end"] + 1e-4):
        raise DeclarationError(
            f"{take}: shot {s['src']} plays {begin:g}-{begin + need:g} s, outside "
            f"the accepted range {s['range']} ({bound['start']:g}-{bound['end']:g} s)"
        )


def plan(
    script: dict,
    shots_doc: dict,
    language: str,
    *,
    take_file,
    seconds,
    source_file,
    words_of,
    lead=LEAD,
    gap=GAP,
    end=END,
    window=None,
    find=None,
    library=None,
) -> dict:
    """The explainer's timeline: when each line is said, the shots under it, the
    callouts. `take_file(name)`, `seconds(path)`, `source_file(src)`,
    `words_of(segment)`, `window(path, need, length)` (where a shot's `at` is
    `"auto"`, UR77), `find(path, phrase)` (where its `at` or `moment` is
    `{"find": ...}`, UR93) and `library(candidate, range)` (where its `src` is
    `library:<candidate>`, UR77) are the build's, so this is a pure function of them."""
    if window is None:
        from urdido.window import window
    if find is None:
        from urdido.footage import find as described

        def find(path, phrase):
            return described(path, phrase, Path(path).parent)

    by_take = {s["take"]: s["shots"] for s in shots_doc["segments"]}
    t, segments, shots = lead, [], []
    script_lines = lines(script, language)
    read = {take for take, _, _ in script_lines}
    unread = [take for take in by_take if take not in read]
    if unread:
        raise DeclarationError(
            f"shots: segment {', '.join(unread)} names a take the explainer "
            "never reads; "
            f"it reads {', '.join(take for take, _, _ in script_lines)} "
            "(intro, each chapter's card and result, outro)"
        )
    for i, (take, text, chapter) in enumerate(script_lines):
        file = take_file(take)
        if not Path(file).exists():
            raise Refused(f"missing take {file}: buy the narration first")
        voice = seconds(file)
        length = voice + (end if i == len(script_lines) - 1 else gap)
        if i == 0:
            length += lead  # the first shots also cover the lead-in
        start = 0.0 if i == 0 else t
        segments.append(
            {
                "take": take,
                "file": str(file),
                "voice_at": round(t, 3),
                "voice": round(voice, 3),
                "start": round(start, 3),
                "length": round(length, 3),
                "text": text,
                "chapter": chapter,
            }
        )
        declared = by_take.get(take)
        if not declared:
            raise DeclarationError(f"the shots declare nothing for {take}")
        fixed = sum(s["dur"] for s in declared if "dur" in s)
        free = [s for s in declared if "dur" not in s]
        share = (length - fixed) / len(free) if free else 0
        if free and share < 1.5:
            raise DeclarationError(f"{take}: {share:.1f} s per free shot is too short")
        at = start
        for s in declared:
            dur = s.get("dur", share)
            s, path, bound = located(s, take, source_file, library)
            speed = held(s, SHOT, "speed")
            measured = s.get("at") == "auto"
            found = None
            for field in ("moment", "at"):
                if isinstance(s.get(field), dict):
                    # UR93: the shot of the footage that shows what the pin names.
                    phrase = s[field].get("find")
                    if not isinstance(phrase, str) or not phrase.strip():
                        raise DeclarationError(
                            f"{take}: shot {s['src']} {field} is a second or "
                            f'{{"find": "what it shows"}}, not {s[field]!r}'
                        )
                    shot = find(str(path), phrase)
                    found = {
                        "find": phrase,
                        "shot": [shot["start"], shot["end"]],
                        "shows": shot.get("shows", ""),
                    }
                    s = {**s, field: shot["start"]}
            if "moment" in s:
                # UR84: a moment of the footage lands on a word of this line's take.
                begin = met(s, segments[-1], words_of, at, dur, speed, seconds(path))
                within(bound, s, take, begin, dur * speed)
                shots.append(
                    {
                        "src": s["src"],
                        "file": str(path),
                        "at": round(begin, 3),
                        "dur": round(dur, 3),
                        "speed": speed,
                        "still": ":" in s["src"] and not bound,
                        "start": round(at, 3),
                        "moment": s["moment"],
                        "word": s["word"],
                        **({"box": s["box"]} if "box" in s else {}),
                        **({"found": found} if found else {}),
                        **({"library": bound["binding"]} if bound else {}),
                    }
                )
                at += dur
                continue
            if measured:
                # UR77: past the trailer's black lead-in, logos and still cards.
                asked = window(str(path), dur * speed, seconds(path))
            elif isinstance(s.get("at"), (int, float)) and not isinstance(
                s["at"], bool
            ):
                asked = s["at"]
            else:
                raise DeclarationError(
                    f'{take}: shot {s["src"]} at is a second or "auto", '
                    f"not {s.get('at')!r}"
                )
            begin = min(asked, max(0.0, seconds(path) - dur * speed - 0.05))
            within(bound, s, take, begin, dur * speed)
            shots.append(
                {
                    "src": s["src"],
                    "file": str(path),
                    "at": round(begin, 3),
                    **({"window": "auto"} if measured else {}),
                    "dur": round(dur, 3),
                    "speed": speed,
                    "still": ":" in s["src"] and not bound,
                    "start": round(at, 3),
                    **({"box": s["box"]} if "box" in s else {}),
                    **({"found": found} if found else {}),
                    **({"library": bound["binding"]} if bound else {}),
                }
            )
            at += dur
        t = start + length if i else length
    for seg in segments:
        inside = [
            s
            for s in shots
            if seg["start"] <= s["start"] < seg["start"] + seg["length"] - 1e-6
        ]
        total = sum(s["dur"] for s in inside)
        if abs(total - seg["length"]) > 0.05:
            raise DeclarationError(
                f"{seg['take']}: shots last {total:.2f} s, the line "
                f"{seg['length']:.2f} s"
            )
    return {
        "title": shots_doc["title"],
        "script": script,
        "segments": segments,
        "shots": shots,
        "callouts": callouts(segments, shots_doc.get("callouts", {}), words_of),
        "length": round(t, 3),
    }


class Explainer(Finishing):
    """The explainer pipeline."""

    def explainer(self) -> int:
        source = self.decl["source"]
        script = self.load(self.decl["narration"]["script"])
        shots_doc = self.load(source["shots"])
        takes = Takes(
            script,
            self.path(self.decl["narration"]["takes"]),
            setting(self.decl, "narration", "tempo"),
        )
        footage = Path(self.path(setting(self.decl, "source", "footage")))

        def source_file(src: str) -> Path:
            kind, _, scene = src.partition(":")
            return (
                footage / kind / f"{scene}.webm"
                if scene
                else footage / "src" / f"{src}.mp4"
            )

        def words_of(segment: dict) -> list[dict]:
            take = Path(segment["file"])
            from urdido.narration_words import command

            record = take.with_suffix(".words.json")
            if not record.exists():
                raise Refused(
                    f"no word times for {segment['take']}: "
                    f"run {command(take, language=self.language)}"
                )
            words = json.loads(record.read_text(encoding="utf-8"))
            if words["sha256"] != hashlib.sha256(take.read_bytes()).hexdigest():
                raise Refused(f"{record.name} is of an older take: run {command(take)}")
            return words["words"]

        from urdido.footage import find as described
        from urdido.footage import usable

        def seconds(path) -> float:
            """A take's length; a store clip's, up to its closing card (UR96)."""
            path = Path(path)
            if path.suffix == ".mp4" and path.parent == footage / "src":
                return usable(path)
            return media.seconds(str(path))

        made = plan(
            script,
            shots_doc,
            self.language,
            take_file=lambda name: Path(takes.take_file(self.language, name)),
            seconds=seconds,
            source_file=source_file,
            words_of=words_of,
            lead=setting(self.decl, "source", "lead"),
            gap=setting(self.decl, "source", "gap"),
            end=setting(self.decl, "source", "end"),
            find=lambda path, phrase: described(path, phrase, self.here),
            library=self.library_shot if source.get("library") else None,
        )
        from urdido import endscreen

        shown = endscreen.planned(self.decl, self.language, made["length"], self.path)
        if shown:
            made["endscreen"] = shown
        self.refuse_uncredited(made, source)
        file = self.write_plan(self.name, made)
        print(
            f"{file}: {len(made['segments'])} lines, {len(made['shots'])} shots, "
            f"{made['length']:.1f} s"
        )
        for shot in made["shots"]:
            if shot.get("window") == "auto":
                print(f"  {shot['src']}: at {shot['at']:g} s, past black and stills")
            if shot.get("found"):
                found = shot["found"]
                print(
                    f"  {shot['src']}: {found['find']!r} found in the shot "
                    f"{found['shot'][0]:g}-{found['shot'][1]:g} s: {found['shows']}"
                )
        if self.args.plan:
            return 0
        return self.render_explainer(made, source)

    def library_shot(self, candidate: str, range_id: str) -> dict:
        """UR77: a `library:<candidate>` shot, bound through `urdido library`: rights
        approved, its range accepted and its bytes the ones reviewed, or the plan stops.
        The credit comes with it, so a library shot is never uncredited."""
        from urdido import library

        catalogue = self.decl["source"]["library"]
        try:
            data = library.read(self.path(catalogue))
        except FileNotFoundError:
            raise DeclarationError(
                f"[source] library {catalogue} is not found"
            ) from None
        if candidate not in data["candidates"]:
            raise DeclarationError(
                f"library {catalogue} has no candidate {candidate}; it has "
                f"{', '.join(data['candidates']) or 'none'}"
            )
        if data["candidates"][candidate].get("kind") != "video":
            raise DeclarationError(
                f"library candidate {candidate} is a picture; "
                "an explainer shot plays video"
            )
        asset = library.resolve_asset(
            {
                "library": str(self.path(catalogue)),
                "candidate": candidate,
                "range": range_id,
            },
            self.here,
            load=lambda _: data,
        )
        chosen = asset["library_binding"]["range"]
        return {
            "file": asset["file"],
            "start": chosen["start"],
            "end": chosen["end"],
            "binding": {
                "candidate": candidate,
                "range": range_id,
                **{
                    key: asset[key]
                    for key in ("title", "author", "url", "license", "license_url")
                    if asset.get(key)
                },
            },
        }

    def refuse_uncredited(self, made: dict, source: dict) -> None:
        """UR77: footage the cut shows without a credit in `[source] sources` is refused
        at the plan, before anything is encoded, wherever the video credits its
        footage (`[source] sources` or a `[description]` declared)."""
        if not (source.get("sources") or self.decl.get("description")):
            return
        catalogue = self.load(source["sources"]) if source.get("sources") else {}
        used = dict.fromkeys(s["src"] for s in made["shots"] if ":" not in s["src"])
        missing = [key for key in used if key not in catalogue]
        if missing:
            raise DeclarationError(
                f"[source] sources has no credit for {', '.join(missing)}: each clip "
                "the cut shows is credited with its title, channel and url"
            )

    def render_explainer(self, made: dict, source: dict) -> int:
        """Shots, titles and callouts, the mix, the corner mark, the captions beside."""
        work = self.parts / "explainer"
        (work / "shots").mkdir(parents=True, exist_ok=True)
        files = [
            render_shot(i, shot, work / "shots") for i, shot in enumerate(made["shots"])
        ]
        listing = work / "shots.txt"
        listing.write_text(
            "".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8"
        )
        picture = work / "picture.mp4"
        media.ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(listing),
                "-c",
                "copy",
                str(picture),
            ]
        )
        styles = (
            Path(self.path(source["styles"])).read_text(encoding="utf-8").strip()
            if source.get("styles")
            else DEFAULT_STYLES
        )
        closing = (source.get("closing") or {}).get(self.language, {})
        ass = work / "titles.ass"
        ass.write_text(
            titles(
                made,
                styles,
                closing,
                setting(self.decl, "source", "end"),
                free=(made.get("endscreen") or {}).get("seconds", 0),
            ),
            encoding="utf-8",
        )
        srt = self.out / f"{self.name}.{self.language}.srt"
        srt.write_text(captions_srt(made), encoding="utf-8", newline="")
        # UR129: the shared mixer, so [audio] and the bed's settings reach it.
        sound = self.voice_mix(made, made["length"], work)
        burn = f"subtitles='{filter_path(ass)}'"
        if source.get("fonts"):
            burn += f":fontsdir='{filter_path(Path(self.path(source['fonts'])))}'"
        titled = work / "titled.mp4"
        length = made["length"]
        media.ffmpeg(
            [
                "-i",
                str(picture),
                "-vf",
                f"{burn},fade=t=in:d=0.6,fade=t=out:st={length - 0.8:.3f}:d=0.8",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                str(titled),
            ]
        )
        if self.decl.get("presenter"):
            from urdido import presenter

            titled = Path(
                presenter.overlay(
                    str(titled),
                    [
                        {"at": s["voice_at"], "file": s["file"]}
                        for s in made["segments"]
                    ],
                    presenter.declared(self.decl["presenter"], self.path),
                    self.parts,
                    "x264",
                    self.frame().height,
                    length,
                    script=made["script"],
                )
            )
        if self.decl.get("mark"):
            from urdido import mark

            titled = Path(
                mark.overlay(
                    str(titled),
                    mark.declared(self.decl["mark"], self.path),
                    self.parts,
                    "x264",
                    self.frame().height,
                )
            )
        final = self.out / f"{self.name}.{self.language}.mp4"
        track = self.decl["video"]["languages"][self.language]
        media.ffmpeg(
            [
                "-i",
                str(titled),
                "-i",
                str(sound),
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-t",
                f"{length}",
                "-c:v",
                "copy",
                "-c:a",
                "copy",
                "-metadata:s:a:0",
                f"language={track}",
                "-movflags",
                "+faststart",
                str(final),
            ]
        )
        print(self.checked_output(str(final)))
        if self.decl.get("description"):
            self.describe_explainer(made, source)
        if made.get("endscreen"):
            from urdido import endscreen

            print(
                endscreen.write(
                    self.out, f"{self.name}.{self.language}", made["endscreen"]
                )
            )
        return 0

    def describe_explainer(self, made: dict, source: dict) -> Path:
        """The description: the summary, chapters from the plan, and the credits of the
        footage the cut actually shows (`[source] sources` names each clip's title,
        channel and URL; `[description]` its licence label, URL and changes)."""
        from urdido.publish.description import format_description, write
        from urdido.publish.strings import strings

        options = self.decl["description"]
        words = strings(self.language, options.get("strings"))
        catalogue = self.load(source["sources"]) if source.get("sources") else {}
        intro = (made["script"].get("introTitle") or {}).get(self.language)
        chapters = [f"0:00 {intro or words['intro']}"]
        for segment in made["segments"]:
            if segment["chapter"] is not None:
                at = int(segment["start"])
                title = made["script"]["chapters"][str(segment["chapter"])]["title"]
                chapters.append(f"{at // 60}:{at % 60:02} {title[self.language]}")
        used = dict.fromkeys(s["src"] for s in made["shots"] if ":" not in s["src"])
        missing = [key for key in used if key not in catalogue]
        if missing:
            raise DeclarationError(
                f"[source] sources has no credit for {', '.join(missing)}"
            )
        credits = [
            {
                "title": catalogue[key]["title"],
                "author": catalogue[key]["channel"],
                "url": catalogue[key]["url"],
                "license": options["license_label"],
                "license_url": options.get("license_url", ""),
                "changes": options.get("changes", ""),
            }
            for key in used
        ]
        # UR77: a library shot carries the credit its approval required.
        bound = {}
        for shot in made["shots"]:
            if shot.get("library"):
                bound.setdefault(shot["library"]["candidate"], shot["library"])
        credits += [
            {
                "title": item["title"],
                "author": item["author"],
                "url": item["url"],
                "license": item["license"],
                "license_url": item.get("license_url", ""),
                "changes": options.get("changes", ""),
            }
            for item in bound.values()
        ]
        text = format_description(
            options["summary"],
            chapters,
            credits,
            sources=options.get("sources", []),
            notes=options.get("notes", ""),
            generated=options.get("generated", ""),
            words=words,
        )
        return write(
            self.out,
            f"{self.name}.{self.language}",
            text,
            {"assets": credits, "chapters": chapters},
        )


#: Title, keyword, definition and closing styles, used where `[source] styles` names
#: none; a channel declares its own fonts and colours in that file.
_FORMAT = (
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
    "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
    "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"
)
_WHITE = "&H00FFFFFF"
# name, size, primary, outline colour, back, outline px, alignment, side margin, bottom
_ROWS = [
    ("Key", 84, "&H00111111", _WHITE, "&H00000000", 22, 2, 120, 80),
    ("Def", 42, _WHITE, "&H64000000", "&H00000000", 12, 2, 160, 40),
    ("Title", 140, _WHITE, "&H40000000", "&H00000000", 26, 5, 120, 0),
    ("Sub", 62, _WHITE, "&H40000000", "&H00000000", 16, 5, 120, 0),
    ("Credit", 34, "&H00F0F0F0", "&H90000000", "&H00000000", 10, 2, 120, 64),
]
DEFAULT_STYLES = "\n".join(
    [_FORMAT]
    + [
        f"Style: {name},Arial,{size},{primary},{_WHITE},{outline},{back},"
        f"0,0,0,0,100,100,0,0,3,{width},0,{align},{side},{side},{bottom},1"
        for name, size, primary, outline, back, width, align, side, bottom in _ROWS
    ]
)
W, H, FPS, PAN = 1920, 1080, 30, 1.06


def filter_path(path: Path) -> str:
    return path.as_posix().replace(":", r"\:")


def render_shot(i: int, shot: dict, work: Path) -> Path:
    """One shot fitted to the frame: a 4:3 film over a blurred copy of itself, panned
    slowly (alternating directions), or a film of our own drawn whole. Kept beside a
    stamp of the shot, so an unchanged shot is not encoded again."""
    out = work / f"{i:03d}.mp4"
    stamp = out.with_suffix(".json")
    key = json.dumps(shot, sort_keys=True)
    if out.exists() and stamp.exists() and stamp.read_text(encoding="utf-8") == key:
        return out
    still = shot["still"]
    cw, ch = (W, H) if still else (int(W * PAN) // 2 * 2, int(H * PAN) // 2 * 2)
    d = shot["dur"]
    if still:
        x = "(iw-ow)/2"
    else:
        x = f"(iw-ow)*t/{d}" if i % 2 == 0 else f"(iw-ow)*(1-t/{d})"
    box = ""
    if shot.get("box"):
        x0, y0, x1, y1 = shot["box"]
        box = f"crop=iw*{x1 - x0}:ih*{y1 - y0}:iw*{x0}:ih*{y0},"
    graph = (
        f"[0:v]setpts=(PTS-STARTPTS)/{shot['speed']},{box}fps={FPS},split[a][b];"
        f"[a]scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch},"
        "boxblur=24:2,eq=brightness=-0.08[bg];"
        f"[b]scale={cw}:{ch}:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,crop={W}:{H}:x='{x}':y='(ih-oh)/2',setsar=1,"
        "format=yuv420p[v]"
    )
    media.ffmpeg(
        [
            "-ss",
            f"{shot['at']}",
            "-t",
            f"{d * shot['speed'] + 0.2}",
            "-i",
            shot["file"],
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-t",
            f"{d}",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-r",
            str(FPS),
            str(out),
        ]
    )
    got = media.seconds(str(out))
    if got < d - 0.1:
        raise Refused(
            f"shot {i} ({shot['src']} at {shot['at']}): {got:.2f} s of {d:.2f} s"
        )
    stamp.write_text(key, encoding="utf-8")
    return out


def stamp_ass(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def titles(
    made: dict, styles: str, closing: dict, end: float = END, free: float = 0
) -> str:
    """The title over the opening, each callout when it is said (with its definition),
    and the closing card's words, as the declaration gives them. The closing words stop
    `free` seconds before the end, where an end screen covers the frame (UR3)."""
    head = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
        f"[V4+ Styles]\n{styles}\n\n[Events]\nFormat: Layer, Start, End, Style, "
        "Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    title, _, subtitle = made["title"].partition(": ")
    events = [
        f"Dialogue: 1,{stamp_ass(0.6)},{stamp_ass(5.2)},Title,,0,0,0,,"
        f"{{\\fad(400,500)\\pos(960,450)}}{title}"
    ]
    if subtitle:
        events.append(
            f"Dialogue: 1,{stamp_ass(1.0)},{stamp_ass(5.2)},Sub,,0,0,0,,"
            f"{{\\fad(400,500)\\pos(960,610)}}{subtitle}"
        )
    for a, b, text, meaning in made["callouts"]:
        y = 900 if meaning else 968
        events.append(
            f"Dialogue: 3,{stamp_ass(a)},{stamp_ass(b)},Key,,0,0,0,,"
            f"{{\\an2\\pos(960,{y})\\fad(120,260)\\fscx72\\fscy72"
            f"\\t(0,200,\\fscx100\\fscy100)}}{text}"
        )
        if meaning:
            events.append(
                f"Dialogue: 3,{stamp_ass(a + 0.25)},{stamp_ass(b)},Def,,0,0,0,,"
                f"{{\\an2\\pos(960,1000)\\fad(200,260)}}{meaning}"
            )
    length = made["length"]
    for key, style, y, delay in (
        ("title", "Title", 420, 0.2),
        ("sub", "Sub", 580, 0.5),
        ("credit", "Credit", None, 0.8),
    ):
        if closing.get(key):
            place = f"\\pos(960,{y})" if y else ""
            events.append(
                f"Dialogue: 1,{stamp_ass(length - end + delay)},"
                f"{stamp_ass(length - free)},{style},,0,0,0,,"
                f"{{\\fad(500,0){place}}}{closing[key]}"
            )
    return head + "\n".join(events) + "\n"


def captions_srt(made: dict) -> str:
    """The narration as side captions, each line's words timed across its take."""
    from urdido import captions

    cues = captions.narration_cues(
        [
            {
                "at": s["voice_at"],
                "length": s["voice"],
                "text": s["text"],
                "file": f"{s['take']}.mp3",
            }
            for s in made["segments"]
        ],
        script=made.get("script"),
    )
    return captions.srt(cues)
