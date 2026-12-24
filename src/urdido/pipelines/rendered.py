"""A picture rendered elsewhere, finished by urdido (UR98).

    [source]
    kind = "rendered"
    picture = "render/show.mov"            # a video, alpha allowed (ProRes 4444, qtrle)
    # picture = "render/frames/%05d.png"   # or a frame sequence...
    # fps = 30                             # ...with its rate, declared, never guessed
    timeline = "render/timeline.json"

The cut is composed at `[video] frame` (1920x1080 unless declared, 1080x1920 for a
vertical one) and at the picture's rate; a picture whose shape is not the frame's is
refused rather than stretched (UR132).

A page stepped by a clock, Remotion or Blender draws the picture; urdido does the rest:
the narration mixed over the music and mastered, the captions, the chapters in the
description, the checks and the stale-cut detection, then Shorts and upload as for any
cut. The timeline places what the picture does not carry:

    {"takes": [{"take": "intro", "at": 0.4}, {"take": "chapter-1", "at": 9.2}],
     "footage": [{"src": "footage/src/dolmen.mp4", "at": 3.0, "from": 12.0,
                  "length": 6.0, "sound": -6}],
     "sounds": [{"file": "sfx/hit.wav", "at": 9.0, "gain": -3}],
     "chapters": [{"at": 0, "title": {"pt-BR": "Abertura"}}],
     "length": 64.0}

`takes` names the script's lines (their takes are urdido's, bought by `urdido
prepare`); `footage` lays a span of a clip under the picture, which shows through where
the picture is transparent, and never past the clip's closing card (UR96); a span plays
its clip's own sound where `sound` says so (true, or a gain in dB; silent when absent
or false), and `sounds` places one-shot effects (`from`, `length` and `gain` optional,
UR123). Both mix under the narration with the bed's ducking and the declared `[audio]`
loudness; `[music] footage` sets the bed's level under a span that sounds (0 silences it
there, with the same `ramp`), and absent the bed ducks only under the takes (UR131).
`length`, where given, must agree with the picture's own within a frame.
Stepping a page by a clock stays with whoever draws it.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from urdido import media
from urdido.audio import mix
from urdido.declaration import setting
from urdido.errors import DeclarationError, Refused
from urdido.pipelines.explainer import FPS, H, W, captions_srt
from urdido.pipelines.finishing import Finishing


def picture_length(picture: str, fps, seconds=None, frames=None) -> float:
    """The picture's seconds: a video's own, or its frame count over its rate."""
    if "%" in picture:
        if not isinstance(fps, (int, float)) or isinstance(fps, bool) or fps <= 0:
            raise DeclarationError(
                f"[source] picture {picture} is a frame sequence; declare "
                "[source] fps, "
                "its rate is never guessed"
            )
        count = frames(picture) if frames else count_frames(picture)
        if not count:
            raise Refused(f"[source] picture {picture} names no frame")
        return count / float(fps)
    if not Path(picture).is_file():
        raise Refused(f"[source] picture {picture} is not there; render it first")
    return (seconds or media.seconds)(picture)


def picture_size(picture: str, size=None) -> tuple[int, int]:
    """The picture's width and height: a video's own, or its first frame's."""
    file = picture
    if "%" in picture:
        folder = Path(picture).parent
        prefix, _, rest = Path(picture).name.partition("%")
        suffix = rest.split("d", 1)[1] if "d" in rest else ""
        first = sorted(folder.glob(f"{prefix}*{suffix}"))
        if not first:
            raise Refused(f"[source] picture {picture} names no frame")
        file = str(first[0])
    return (size or media.size)(file)


def fits_frame(picture: str, got: tuple[int, int], frame: tuple[int, int]) -> None:
    """UR132: a picture is scaled to the declared frame, never stretched: one whose
    shape is not the frame's is refused by name."""
    (w, h), (fw, fh) = got, frame
    if abs(w / h - fw / fh) > 0.01 * (fw / fh):
        raise Refused(
            f"[source] picture {picture} is {w}x{h}, not the shape of [video] frame "
            f"{fw}x{fh}; render it at that frame or declare the frame it was drawn at"
        )


def count_frames(pattern: str) -> int:
    """How many frames of a `%05d` pattern exist, counted from its first."""
    folder = Path(pattern).parent
    prefix, _, rest = Path(pattern).name.partition("%")
    suffix = rest.split("d", 1)[1] if "d" in rest else ""
    return sum(
        1
        for f in folder.glob(f"{prefix}*{suffix}")
        if f.name[len(prefix) : len(f.name) - len(suffix)].isdigit()
    )


def gain_of(value, where: str) -> float | None:
    """A footage span's `sound`: None for silent, else its gain in dB (UR123)."""
    if value is None or value is False:
        return None
    if value is True:
        return 0.0
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    raise DeclarationError(
        f"{where} has sound = {value!r}; say true, false or a gain in dB"
    )


def placed_sounds(timeline: dict, length: float, seconds) -> list[dict]:
    """The timeline's one-shot `sounds`, each `{file, at, from, length, gain}`, refused
    where one runs past the picture's end (UR123)."""
    out = []
    for n, sound in enumerate(timeline.get("sounds") or []):
        where = f"the timeline's sounds[{n}]"
        if not isinstance(sound, dict) or "file" not in sound or "at" not in sound:
            raise DeclarationError(f"{where} needs a file and an at")
        start = float(sound.get("from", 0))
        lasts = (
            float(sound["length"])
            if sound.get("length") is not None
            else seconds(sound["file"]) - start
        )
        at = float(sound["at"])
        if at + lasts > length + 1e-6:
            raise Refused(
                f"{where} ({sound['file']}) runs {at + lasts - length:.2f} s past the "
                "picture's end; shorten it with length"
            )
        gain = gain_of(sound.get("gain", True), where)
        out.append(
            {"file": sound["file"], "at": at, "from": start, "length": lasts,
             "gain": gain}
        )  # fmt: skip
    return out


def plan(
    timeline: dict, length: float, fps: float, takes, language: str, seconds
) -> dict:
    """The timeline as a plan: the explainer's segments, footage spans and their sound,
    the one-shot sounds, length."""
    declared = timeline.get("length")
    if declared is not None and abs(float(declared) - length) > 1.0 / fps + 1e-6:
        raise Refused(
            f"the timeline says {float(declared):g} s and the picture lasts "
            f"{length:g} s; "
            "render the picture again or correct the timeline's length"
        )
    segments = []
    for placed in timeline.get("takes") or []:
        name = placed["take"]
        if name not in takes.lines:
            raise DeclarationError(
                f"the timeline places {name}, which the script has no line for"
            )
        file = takes.take_file(language, name)
        if not Path(file).exists():
            raise Refused(f"missing take {file}: buy the narration first")
        voice = seconds(file)
        at = float(placed["at"])
        if at + voice > length + 1e-6:
            raise Refused(
                f"{name} runs {at + voice - length:.2f} s past the picture's end"
            )
        segments.append(
            {
                "take": name,
                "file": str(file),
                "voice_at": round(at, 3),
                "voice": round(voice, 3),
                "start": round(at, 3),
                "length": round(voice, 3),
                "text": takes.lines[name][language],
                "chapter": None,
            }
        )
    segments.sort(key=lambda s: s["voice_at"])
    shots = []
    for n, span in enumerate(timeline.get("footage") or []):
        shot = {
            "src": span["src"],
            "at": float(span.get("from", 0)),
            "start": float(span["at"]),
            "dur": float(span["length"]),
        }
        gain = gain_of(span.get("sound"), f"the timeline's footage[{n}]")
        if gain is not None:
            shot["sound"] = gain
        shots.append(shot)
    return {
        "length": round(length, 3),
        "fps": fps,
        "segments": segments,
        "shots": shots,
        "sounds": placed_sounds(timeline, length, lambda f: seconds(f)),
        "chapters": timeline.get("chapters") or [],
    }


def sounding_spans(made: dict) -> list:
    """UR131: where footage plays its own sound, as spans the bed ducks under."""
    from urdido.audio.mix import Take

    return [
        Take(shot["src"], shot["start"], shot["dur"])
        for shot in made["shots"]
        if "sound" in shot
    ]


def sounds_of(made: dict, paths, audible=media.has_audio) -> list[mix.Sound]:
    """What plays besides the narration and the bed (UR123): each footage span that
    keeps its clip's sound, and each one-shot sound, as the mixer places them. A span
    asked to sound whose clip has no audio is refused by name."""
    out = []
    for shot in made["shots"]:
        if "sound" not in shot:
            continue
        file = paths(shot["src"])
        if not audible(file):
            raise Refused(
                f"{shot['src']} has no sound to play under its span; drop its sound"
            )
        out.append(
            mix.Sound(file, shot["at"], shot["start"], shot["dur"], shot["sound"])
        )
    for sound in made.get("sounds") or []:
        out.append(
            mix.Sound(
                paths(sound["file"]),
                sound["from"],
                sound["at"],
                sound["length"],
                sound["gain"] or 0.0,
            )
        )
    return out


def pieces(shots: list[dict], length: float, fps: float) -> list[dict]:
    """UR138: the footage track as consecutive pieces on the frame grid, each a span of
    one shot or black (`shot` None), `frames` long. Where shots overlap, the later one
    shows, as it lay on top when each was overlaid. A piece of a shot starts in its
    clip at `at`."""
    total = round(length * fps)
    spans = [
        (
            max(0, round(s["start"] * fps)),
            min(total, round((s["start"] + s["dur"]) * fps)),
        )
        for s in shots
    ]
    edges = sorted({0, total, *(e for span in spans for e in span if 0 <= e <= total)})
    out: list[dict] = []
    for begin, end in zip(edges, edges[1:], strict=False):
        owner = next(
            (n for n in range(len(shots) - 1, -1, -1)
             if spans[n][0] <= begin and end <= spans[n][1]),
            None,
        )  # fmt: skip
        if out and out[-1]["shot"] == owner:
            out[-1]["frames"] += end - begin
            continue
        at = (
            None
            if owner is None
            else shots[owner]["at"] + (begin - spans[owner][0]) / fps
        )
        out.append({"shot": owner, "at": at, "frames": end - begin})
    return out


# UR139: every piece carries the same colour tags. Pieces cut from clips tagged bt709,
# bt470bg or not at all made ffmpeg rebuild the composite's filters at each change, and
# the picture ended early with exit 0 (Jogarei TV, 2026-12-23: 218 s of 624).
COLOUR = "setparams=range=tv:colorspace=bt709:color_trc=bt709:color_primaries=bt709"
COLOUR_OUT = [
    "-color_range", "tv", "-colorspace", "bt709",
    "-color_trc", "bt709", "-color_primaries", "bt709",
]  # fmt: skip


def piece_args(
    piece: dict, file: str | None, fps: float, frame: tuple[int, int], out: str
) -> list:
    """ffmpeg's arguments for one piece of the footage track: exactly `frames` frames
    at the frame and rate, a clip's last frame held should it end a frame early, in
    the colour tags every piece shares (UR139)."""
    width, height = frame
    every = f"{fps:g}"
    if file is None:
        source = ["-f", "lavfi", "-i", f"color=black:s={width}x{height}:r={every}"]
        shape = f"format=yuv420p,{COLOUR}"
    else:
        source = ["-ss", f"{piece['at']:.3f}", "-i", file]
        shape = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,fps={every},"
            f"tpad=stop=-1:stop_mode=clone,format=yuv420p,{COLOUR}"
        )
    return [
        *source,
        "-vf",
        shape,
        "-frames:v",
        str(piece["frames"]),
        "-r",
        every,
        *COLOUR_OUT,
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "14",
        out,
    ]


def composite(
    picture: str,
    fps,
    shots: list[dict],
    length: float,
    out: str,
    paths,
    frame: tuple[int, int] = (W, H),
) -> list:
    """ffmpeg's arguments for the picture over its footage, at the declared frame and
    the picture's rate (UR132).

    UR138: the footage is never N seeking inputs under N timed overlays, which queued
    frames until ffmpeg deadlocked on a program of 20 shots. Each span of the track is
    cut first to its own piece (a few encoded at a time), the pieces are
    listed for ffmpeg's concat, and the composite reads two inputs that move together:
    that list and the picture. The pieces sit in `<out>.pieces/` beside the output."""
    from urdido.footage import usable

    for shot in shots:
        room = usable(paths(shot["src"])) - shot["at"]
        if shot["dur"] > room + 1e-3:
            raise Refused(
                f"{shot['src']} from {shot['at']:g} s runs {shot['dur'] - room:.2f} s "
                "into its closing card or past its end; start it earlier or shorten it"
            )
    width, height = frame
    every = f"{fps:g}"
    folder = Path(f"{out}.pieces")
    folder.mkdir(parents=True, exist_ok=True)
    track = pieces(shots, length, float(fps))
    jobs, listing = [], []
    for n, piece in enumerate(track):
        file = None if piece["shot"] is None else paths(shots[piece["shot"]]["src"])
        made = folder / f"{n:04d}.mp4"
        args = piece_args(piece, file, float(fps), frame, str(made))
        jobs.append(lambda args=args: media.ffmpeg(args))
        listing.append(f"file '{made.name}'")
    media.pool(jobs)
    joined = folder / "pieces.txt"
    joined.write_text("\n".join(listing) + "\n", encoding="utf-8")
    inputs = ["-f", "concat", "-safe", "0", "-i", str(joined)]
    rate = ["-framerate", f"{fps:g}"] if "%" in picture else []
    inputs += [*rate, "-i", picture]
    graph = [
        f"[0:v]fps={every},setpts=PTS-STARTPTS[bg]",
        f"[1:v]scale={width}:{height},fps={every},format=rgba[pic]",
        "[bg][pic]overlay=format=auto:eof_action=pass,format=yuv420p[out]",
    ]
    return [
        *inputs,
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[out]",
        "-an",
        "-t",
        f"{length:.3f}",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        out,
    ]


def whole_picture(file: str, length: float, fps: float) -> None:
    """UR139: refuse a composite that ends before its length. ffmpeg can stop early
    and exit 0, and the short picture was found only downstream, by whoever grabbed a
    frame past its end."""
    made = media.seconds(file)
    if made < length - 1.5 / fps:
        raise Refused(
            f"the picture over its footage ends at {made:.1f} s of {length:.1f} s; "
            "ffmpeg stopped early without an error"
        )


def chapter_lines(chapters: list[dict], language: str) -> list[str]:
    from urdido.languages import in_language

    lines = []
    for chapter in chapters:
        at = int(chapter["at"])
        title = in_language(
            chapter["title"], language, "title", "the timeline's chapters"
        )
        lines.append(f"{at // 60}:{at % 60:02} {title}")
    return lines


class Rendered(Finishing):
    """UR98: the `rendered` source kind."""

    def rendered(self) -> int:
        from urdido.declaration import silent_of
        from urdido.narration import Silence, Takes

        source = self.decl["source"]
        picture = self.path(source["picture"])
        fps = source.get("fps") or FPS
        length = picture_length(picture, source.get("fps") if "%" in picture else fps)
        timeline = self.load(source["timeline"])
        if silent_of(self.decl):  # UR125
            if timeline.get("takes"):
                raise DeclarationError(
                    f"{source['timeline']}: a silent video places no take; drop the "
                    "timeline's takes, or drop [video] silent and declare [narration]"
                )
            script, takes = {}, Silence()
        else:
            script = self.load(self.decl["narration"]["script"])
            takes = Takes(
                script,
                self.path(self.decl["narration"]["takes"]),
                setting(self.decl, "narration", "tempo"),
            )
        made = plan(
            timeline,
            length,
            float(fps),
            takes,
            self.language,
            lambda f: media.seconds(self.path(str(f))),
        )
        made["script"] = script
        file = self.write_plan(self.name, made)
        print(
            f"{file}: {len(made['segments'])} takes over a rendered picture, "
            f"{len(made['shots'])} footage spans, {length:.1f} s"
        )
        if self.args.plan:
            return 0
        frame = self.frame()
        size = (frame.width, frame.height)
        fits_frame(source["picture"], picture_size(picture), size)
        work = self.parts / "rendered"
        work.mkdir(parents=True, exist_ok=True)
        base = work / "picture.mp4"
        media.ffmpeg_watched(
            composite(
                picture, float(fps), made["shots"], length, str(base), self.path, size
            ),
            "Sound and picture: the picture over its footage",
            length,
        )
        whole_picture(str(base), length, float(fps))
        shutil.rmtree(f"{base}.pieces", ignore_errors=True)
        srt = self.out / f"{self.name}.{self.language}.srt"
        srt.write_text(captions_srt(made), encoding="utf-8", newline="")
        final = self.out / f"{self.name}.{self.language}.mp4"
        track = self.decl["video"]["languages"][self.language]
        # UR125: a silent video with nothing else to hear has no audio stream.
        audio = []
        heard = any("sound" in shot for shot in made["shots"])
        if made["segments"] or made["sounds"] or heard or self.bed_file():
            sound = self.mix(made, length, work)
            audio = ["-i", str(sound), "-map", "0:v", "-map", "1:a"]
            audio_out = ["-c:a", "copy", "-metadata:s:a:0", f"language={track}"]
        else:
            audio_out = ["-an"]
        media.ffmpeg(
            [
                "-i",
                str(base),
                *audio,
                "-t",
                f"{length}",
                "-c:v",
                "copy",
                *audio_out,
                "-movflags",
                "+faststart",
                str(final),
            ]
        )
        print(self.checked_output(str(final)))
        if self.decl.get("description"):
            self.describe_rendered(made)
        return 0

    def mix(self, made: dict, length: float, work: Path) -> Path:
        """UR123: the takes, the footage and timeline sounds, and the ducked bed,
        which ducks under the footage that sounds as well (UR131)."""
        return self.voice_mix(
            made, length, work, sounds_of(made, self.path), sounding_spans(made)
        )

    def describe_rendered(self, made: dict) -> Path:
        """The description: the summary and the timeline's chapters."""
        from urdido.publish.description import format_description, in_language, write
        from urdido.publish.strings import strings

        options = self.decl["description"]
        words = strings(self.language, options.get("strings"))
        text = format_description(
            in_language(options.get("summary", ""), self.language, "summary"),
            chapter_lines(made["chapters"], self.language),
            [],
            sources=options.get("sources", []),
            notes=in_language(options.get("notes", ""), self.language, "notes"),
            generated=in_language(
                options.get("generated", ""), self.language, "generated"
            ),
            words=words,
        )
        return write(
            self.out,
            f"{self.name}.{self.language}",
            text,
            {"chapters": made["chapters"]},
        )
