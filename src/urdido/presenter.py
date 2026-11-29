"""A drawn presenter on screen, its mouth moving with the narration (UR78).

    [presenter]
    sprites = "hosts/capi"      # a folder of <pose>-<mouth>.png, transparent
    pose = "neutral"            # the pose shown (the default)
    corner = "bottom-right"     # where it stands (the default)
    height = 420                # its height at 1080p, in px (the default)
    margin = [40, 0]            # from the corner, at 1080p (the default)
    open = -24.0                # a window this loud (dBFS) opens the mouth wide
    half = -36.0                # this loud half opens it; quieter, it is closed

The mouth follows each placed take's loudness, read in windows of a fifteenth of a
second: `<pose>-closed.png`, `<pose>-half.png` and `<pose>-open.png`, closed between
lines. The sprites are laid over the finished picture as one image sequence, after the
titles and before the corner mark, so the presenter stands over the footage and under
nothing the video declares. A sprite set without the three mouths of its pose is
refused by name before anything is encoded.

Poses chosen by a cue in the script or a rule (pointing when a card enters), and a
presenter per speaker, hidden on the lines it does not read, are the next steps.
"""

from __future__ import annotations

import array
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path

from urdido.errors import DeclarationError

WINDOW = 1 / 15
MOUTHS = ("closed", "half", "open")
RATE = 8000


@dataclass(frozen=True)
class Presenter:
    sprites: Path
    pose: str = "neutral"
    corner: str = "bottom-right"
    height: int = 420
    margin: tuple[int, int] = (40, 0)
    open: float = -24.0
    half: float = -36.0

    def sprite(self, mouth: str) -> Path:
        return self.sprites / f"{self.pose}-{mouth}.png"


def declared(spec: dict, resolve) -> Presenter:
    """The declared presenter, its sprite set checked whole."""
    if not isinstance(spec.get("sprites"), str):
        raise DeclarationError("[presenter] sprites names the folder of its sprites")
    corner = spec.get("corner", "bottom-right")
    if corner not in ("bottom-right", "bottom-left", "top-right", "top-left"):
        raise DeclarationError(
            f"[presenter] corner is {corner!r}; it is a frame corner"
        )
    presenter = Presenter(
        Path(resolve(spec["sprites"])),
        spec.get("pose", "neutral"),
        corner,
        int(spec.get("height", 420)),
        tuple(spec.get("margin", (40, 0))),
        float(spec.get("open", -24.0)),
        float(spec.get("half", -36.0)),
    )
    missing = [m for m in MOUTHS if not presenter.sprite(m).is_file()]
    if missing:
        names = ", ".join(presenter.sprite(m).name for m in missing)
        raise DeclarationError(
            f"[presenter] {presenter.sprites} has no {names}: a pose draws each mouth"
        )
    return presenter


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


def spans(
    takes: list[dict], length: float, presenter: Presenter, level_of=levels
) -> list[tuple[str, float]]:
    """The mouth over the whole video, as (mouth, seconds) spans: each placed take
    (`{"at", "file"}`) by its windows' loudness, closed everywhere else."""
    frames = math.ceil(length / WINDOW)
    shown = ["closed"] * frames
    for take in takes:
        first = round(take["at"] / WINDOW)
        for i, level in enumerate(level_of(take["file"])):
            if 0 <= first + i < frames:
                shown[first + i] = mouth(level, presenter)
    merged: list[tuple[str, float]] = []
    for state in shown:
        if merged and merged[-1][0] == state:
            merged[-1] = (state, merged[-1][1] + WINDOW)
        else:
            merged.append((state, WINDOW))
    return merged


def sequence(spans_: list[tuple[str, float]], presenter: Presenter, out: Path) -> Path:
    """The spans as an ffconcat image sequence of the pose's mouths."""
    lines = ["ffconcat version 1.0"]
    for state, seconds in spans_:
        lines += [
            f"file '{presenter.sprite(state).as_posix()}'",
            f"duration {seconds:.4f}",
        ]
    if spans_:  # the concat demuxer holds the last image only when it is listed again
        lines.append(f"file '{presenter.sprite(spans_[-1][0]).as_posix()}'")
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
    presenter: Presenter,
    parts: Path,
    encoder: str,
    height: int,
    length: float,
) -> str:
    """Lay the presenter over a finished picture for its whole length."""
    from urdido import media

    listing = sequence(
        spans(takes, length, presenter), presenter, parts / "presenter.ffconcat"
    )
    x, y = position(presenter, height)
    tall = round(presenter.height * height / 1080)
    output = str(parts / "presented.mp4")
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
    return output
