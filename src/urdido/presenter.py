"""A drawn presenter on screen, its mouth moving with the narration (UR78).

    [presenter]
    sprites = "hosts/capi"      # a folder of <pose>-<mouth>.png, transparent
    pose = "neutral"            # the pose it holds (the default)
    poses = { "chapter-2" = "pointing" }   # another pose for a line, by its name
    corner = "bottom-right"     # where it stands (the default)
    height = 420                # its height at 1080p, in px (the default)
    margin = [40, 0]            # from the corner, at 1080p (the default)
    open = -24.0                # a window this loud (dBFS) opens the mouth wide
    half = -36.0                # this loud half opens it; quieter, it is closed

    [presenter.by_speaker.tuki] # a second host, for the lines `read_by` gives Tuki
    sprites = "hosts/tuki"
    corner = "bottom-left"

The mouth follows each placed take's loudness, read in windows of a fifteenth of a
second: `<pose>-closed.png`, `<pose>-half.png` and `<pose>-open.png`, closed between
lines. A line's pose is the one `poses` names for it, else `pose`.

Where speakers are declared (the script's `speakers` and `read_by`, UR80), a presenter
under `by_speaker` stands for its speaker, and the `[presenter]` one for every other
line. Each shows from the start of a line it reads until another presenter's line
begins, and is hidden otherwise, so a duel shows the host who is talking. The sprites
are laid over the finished picture as one image sequence per presenter, after the
titles and before the corner mark. A pose missing a mouth is refused by name before
anything is encoded.
"""

from __future__ import annotations

import array
import math
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from urdido.errors import DeclarationError

WINDOW = 1 / 15
MOUTHS = ("closed", "half", "open")
RATE = 8000
CORNERS = ("bottom-right", "bottom-left", "top-right", "top-left")


def blank_png() -> bytes:
    """A transparent pixel as a PNG, what a hidden presenter shows."""
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)  # 1x1, 8 bits, RGBA
    pixel = zlib.compress(b"\x00\x00\x00\x00\x00")  # filter byte, then RGBA 0,0,0,0
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", pixel)
        + chunk(b"IEND", b"")
    )


@dataclass(frozen=True)
class Presenter:
    sprites: Path
    pose: str = "neutral"
    corner: str = "bottom-right"
    height: int = 420
    margin: tuple[int, int] = (40, 0)
    open: float = -24.0
    half: float = -36.0
    poses: dict = field(default_factory=dict)
    speaker: str | None = None

    def sprite(self, mouth: str, pose: str | None = None) -> Path:
        return self.sprites / f"{pose or self.pose}-{mouth}.png"

    def pose_of(self, line: str | None) -> str:
        return self.poses.get(line, self.pose) if line else self.pose


def one(spec: dict, resolve, where: str, speaker: str | None = None) -> Presenter:
    """One declared presenter, every pose it uses checked whole."""
    if not isinstance(spec.get("sprites"), str):
        raise DeclarationError(f"{where} sprites names the folder of its sprites")
    corner = spec.get("corner", "bottom-right")
    if corner not in CORNERS:
        raise DeclarationError(f"{where} corner is {corner!r}; it is a frame corner")
    presenter = Presenter(
        Path(resolve(spec["sprites"])),
        spec.get("pose", "neutral"),
        corner,
        int(spec.get("height", 420)),
        tuple(spec.get("margin", (40, 0))),
        float(spec.get("open", -24.0)),
        float(spec.get("half", -36.0)),
        dict(spec.get("poses") or {}),
        speaker,
    )
    for pose in dict.fromkeys([presenter.pose, *presenter.poses.values()]):
        missing = [m for m in MOUTHS if not presenter.sprite(m, pose).is_file()]
        if missing:
            names = ", ".join(presenter.sprite(m, pose).name for m in missing)
            raise DeclarationError(
                f"{where} {presenter.sprites} has no {names}: a pose draws each mouth"
            )
    return presenter


def declared(spec: dict, resolve) -> list[Presenter]:
    """Every declared presenter: `[presenter]`'s own, then one per speaker."""
    found = []
    if spec.get("sprites") is not None:
        found.append(one(spec, resolve, "[presenter]"))
    for speaker, own in (spec.get("by_speaker") or {}).items():
        found.append(one(own, resolve, f"[presenter.by_speaker.{speaker}]", speaker))
    if not found:
        raise DeclarationError("[presenter] declares no sprites")
    return found


def levels(file: str) -> list[float]:
    """A take's loudness in dBFS, one value per window."""
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            file,
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "s16le",
            "-",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=True,
    ).stdout
    samples = array.array("h")
    samples.frombytes(raw[: len(raw) // 2 * 2])
    step = round(RATE * WINDOW)
    out = []
    for i in range(0, len(samples), step):
        chunk = samples[i : i + step]
        power = sum(s * s for s in chunk) / max(1, len(chunk))
        out.append(20 * math.log10(math.sqrt(power) / 32768) if power else -120.0)
    return out


def mouth(level: float, presenter: Presenter) -> str:
    if level >= presenter.open:
        return "open"
    if level >= presenter.half:
        return "half"
    return "closed"


def line_of(take: dict) -> str:
    return os.path.splitext(os.path.basename(str(take["file"])))[0]


def owner(take: dict, script: dict | None, speakers: set[str]) -> str | None:
    """Whose presenter a take shows: its speaker's, where that speaker has one."""
    who = ((script or {}).get("read_by") or {}).get(line_of(take))
    return who if who in speakers else None


def spans(
    takes: list[dict],
    length: float,
    presenter: Presenter,
    level_of=levels,
    script: dict | None = None,
    speakers: set[str] | None = None,
) -> list[tuple[Path | None, float]]:
    """What the presenter shows over the whole video, as (sprite, seconds) spans, None
    where it is hidden: each of its takes by its windows' loudness in the line's pose,
    the mouth closed until another presenter's line begins."""
    speakers = speakers or set()
    frames = math.ceil(length / WINDOW)
    ordered = sorted(takes, key=lambda t: t["at"])
    mine = [owner(t, script, speakers) == presenter.speaker for t in ordered]
    shown: list[Path | None] = [
        presenter.sprite("closed") if (not ordered or mine[0]) else None
    ] * frames
    for n, take in enumerate(ordered):
        first = round(take["at"] / WINDOW)
        until = round(ordered[n + 1]["at"] / WINDOW) if n + 1 < len(ordered) else frames
        pose = presenter.pose_of(line_of(take))
        for i in range(max(0, first), min(until, frames)):
            shown[i] = presenter.sprite("closed", pose) if mine[n] else None
        if not mine[n]:
            continue
        for i, level in enumerate(level_of(take["file"])):
            if 0 <= first + i < min(until, frames):
                shown[first + i] = presenter.sprite(mouth(level, presenter), pose)
    merged: list[tuple[Path | None, float]] = []
    for state in shown:
        if merged and merged[-1][0] == state:
            merged[-1] = (state, merged[-1][1] + WINDOW)
        else:
            merged.append((state, WINDOW))
    return merged


def sequence(spans_: list[tuple[Path | None, float]], out: Path) -> Path:
    """The spans as an ffconcat image sequence, a transparent pixel where hidden."""
    blank = out.with_name("presenter-blank.png")
    blank.write_bytes(blank_png())

    def path(sprite: Path | None) -> str:
        return (sprite or blank).as_posix()

    lines = ["ffconcat version 1.0"]
    for sprite, seconds in spans_:
        lines += [f"file '{path(sprite)}'", f"duration {seconds:.4f}"]
    if spans_:  # the concat demuxer holds the last image only when it is listed again
        lines.append(f"file '{path(spans_[-1][0])}'")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def position(presenter: Presenter, height: int) -> tuple[str, str]:
    scale = height / 1080
    mx, my = (round(v * scale) for v in presenter.margin)
    vertical, horizontal = presenter.corner.split("-")
    x = str(mx) if horizontal == "left" else f"W-w-{mx}"
    y = str(my) if vertical == "top" else f"H-h-{my}"
    return x, y


def overlay(
    video: str,
    takes: list[dict],
    presenters: list[Presenter] | Presenter,
    parts: Path,
    encoder: str,
    height: int,
    length: float,
    script: dict | None = None,
) -> str:
    """Lay each presenter over a finished picture for its whole length."""
    from urdido import media

    if isinstance(presenters, Presenter):
        presenters = [presenters]
    speakers = {p.speaker for p in presenters if p.speaker}
    for n, presenter in enumerate(presenters):
        found = spans(takes, length, presenter, script=script, speakers=speakers)
        listing = sequence(found, parts / f"presenter-{n}.ffconcat")
        x, y = position(presenter, height)
        tall = round(presenter.height * height / 1080)
        output = str(parts / f"presented-{n}.mp4")
        graph = (
            f"[1:v]format=rgba,scale=-1:{tall}[p];"
            f"[0:v][p]overlay={x}:{y}:format=auto:eof_action=pass"
        )
        media.ffmpeg(
            [
                "-i",
                video,
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(listing),
                "-filter_complex",
                graph,
                *media.video_codec(encoder, 20),
                "-pix_fmt",
                "yuv420p",
                "-an",
                output,
            ]
        )
        video = output
    return video
