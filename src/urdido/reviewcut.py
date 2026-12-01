"""urdido's finished-cut checks on an MP4 another tool rendered (UR97).

    urdido review render/show.mp4 [--with show.review-inputs.json]

A video rendered elsewhere was reviewed by watching it whole, though urdido holds the
checks that catch what the owner found that way. Each check reads what it needs, so
the inputs beside the file are optional, and a check that cannot run is named as
skipped with the input it lacks:

- the MP4 alone: flashes, loudness (-14 LUFS within 1 LU), true peak (under -1 dBTP),
  and a picture held still or black longer than 3 s;
- `segments`, the cut's pieces with the footage under them (`{"at", "length",
  "source", "from"}`): a stretch of footage shown twice, and a piece that runs into its
  clip's closing card (UR96; `urdido footage <clip>` finds or confirms it);
- `takes`, the voice with its word times (`{"file", "text", "at", "words"}`, `words` a
  list or a `.words.json`; without it, the take's own): a last word cut short (UR95).

    {"segments": [{"at": 0, "length": 8.5, "source": "footage/src/dolmen.mp4",
                   "from": 12}],
     "takes": [{"file": "voice/intro.mp3", "text": "Olha esse bicho!", "at": 0.4}]}

It writes `<file>.review.json` and `<file>.review.html` beside the MP4, with a frame
at each piece's start and each finding, and exits 1 when anything was found.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from urdido import media

TARGET, TOLERANCE, CEILING = -14.0, 1.0, -1.0
#: A still or black stretch longer than this reads as a stall.
HELD = 3.0


def picture(file: Path, measure=None, scan=None, loud=None) -> list[dict]:
    """The checks an MP4 answers alone."""
    from urdido import footage, qa

    found = []
    scan = scan or qa.scan_frames
    for flash in qa.flashes(*scan(file)):
        found.append(
            {
                "check": "flash",
                "at": flash["at"],
                "what": f"a flash of {flash['frames']} frame(s)",
            }
        )
    loud = loud or (
        lambda f: media.measure_loudness(
            ["-i", str(f), "-vn", "-af", "loudnorm=print_format=json"]
        )
    )
    level = loud(file)
    integrated, peak = float(level["input_i"]), float(level["input_tp"])
    if abs(integrated - TARGET) > TOLERANCE:
        found.append(
            {
                "check": "loudness",
                "at": None,
                "what": f"{integrated:g} LUFS, not {TARGET:g} within {TOLERANCE:g}",
            }
        )
    if peak > CEILING:
        found.append(
            {
                "check": "true peak",
                "at": None,
                "what": f"{peak:g} dBTP, over {CEILING:g}",
            }
        )
    log = (measure or footage.measured)(str(file))
    index = footage.read(log, "")
    for kind in ("still", "black"):
        for a, b in index[kind]:
            if b - a > HELD:
                found.append(
                    {
                        "check": f"held {kind}",
                        "at": a,
                        "what": f"{kind} from {a:g} to {b:g} s",
                    }
                )
    return found


def pieces(segments: list[dict], end_of=None) -> list[dict]:
    """Footage shown twice, and a piece that plays its clip's closing card."""
    from urdido.footage import end_of as card_of

    end_of = end_of or card_of
    found, shown = [], []
    for seg in sorted(segments, key=lambda s: s["at"]):
        source, start = seg["source"], float(seg.get("from", 0))
        stop = start + float(seg["length"])
        for earlier in shown:
            if (
                earlier["source"] == source
                and earlier["from"] < stop
                and start < earlier["to"]
            ):
                found.append(
                    {
                        "check": "repeated footage",
                        "at": seg["at"],
                        "what": f"{Path(source).name} {max(start, earlier['from']):g}-"
                        f"{min(stop, earlier['to']):g} s, shown at "
                        f"{earlier['at']:g} s already",
                    }
                )
        shown.append({"source": source, "from": start, "to": stop, "at": seg["at"]})
        card = end_of(source) if Path(source).is_file() else None
        if card is not None and stop > card:
            found.append(
                {
                    "check": "closing card",
                    "at": seg["at"] + max(0.0, card - start),
                    "what": f"{Path(source).name} plays its closing card from "
                    f"{card:g} s",
                }
            )
    return found


def voices(takes: list[dict], rules: dict | None = None) -> list[dict]:
    """A take whose last word is cut short."""
    from urdido import prosody
    from urdido.keywords import word_record

    found = []
    for take in takes:
        file = Path(take["file"])
        words = take.get("words")
        if isinstance(words, str):
            words = json.loads(Path(words).read_text("utf-8"))["words"]
        elif words is None:
            words = word_record(file)
        for row in prosody.check(take["text"], words, str(file), rules or {}):
            if row.get("cut"):
                found.append(
                    {
                        "check": "cut ending",
                        "at": take.get("at", 0) + row["at"],
                        "what": f"“{row['sentence']}”: {row['why']}",
                    }
                )
    return found


def review(file: Path, inputs: dict, **seams) -> dict:
    """Every check the inputs allow, and why each other one was skipped."""
    found, ran, skipped = picture(file, **seams.get("picture", {})), ["picture"], {}
    if inputs.get("segments"):
        found += pieces(inputs["segments"], **seams.get("pieces", {}))
        ran.append("segments")
    else:
        skipped["repeated footage, closing card"] = "no segments given"
    if inputs.get("takes"):
        found += voices(inputs["takes"], inputs.get("prosody"))
        ran.append("takes")
    else:
        skipped["cut ending"] = "no takes given"
    found.sort(key=lambda row: (row["at"] is None, row["at"] or 0))
    return {
        "file": str(file),
        "ran": ran,
        "skipped": skipped,
        "findings": found,
        "segments": inputs.get("segments") or [],
    }


def sheet(file: Path, found: dict, frame=None) -> Path:
    """`<file>.review.json` and `.html`, a frame at each piece's start and finding."""
    folder = file.with_name(file.name + ".review")
    folder.mkdir(exist_ok=True)
    frame = frame or (
        lambda at, image: media.ffmpeg(
            [
                "-ss",
                f"{at:.3f}",
                "-i",
                str(file),
                "-frames:v",
                "1",
                "-vf",
                "scale=480:-2",
                str(image),
            ]
        )
    )
    moments = [
        (seg["at"], f"piece from {Path(seg['source']).name}")
        for seg in found["segments"]
    ]
    moments += [
        (row["at"], f"{row['check']}: {row['what']}")
        for row in found["findings"]
        if row["at"] is not None
    ]
    esc = lambda value: html.escape(str(value), quote=True)  # noqa: E731
    cards = []
    for n, (at, label) in enumerate(sorted(moments, key=lambda m: m[0])):
        image = folder / f"{n:03d}.png"
        frame(at, image)
        cards.append(
            f'<article id="s{at:.2f}"><img src="{esc(folder.name)}/{image.name}" '
            f'alt=""><p><b>{at:.2f} s</b> {esc(label)}</p></article>'
        )
    rows = "".join(
        f"<li>{esc(row['check'])}: {esc(row['what'])}"
        + (
            f' <a href="#s{row["at"]:.2f}">{row["at"]:.2f} s</a>'
            if row["at"] is not None
            else ""
        )
        + "</li>"
        for row in found["findings"]
    )
    skipped = "".join(
        f"<li>{esc(k)}: {esc(v)}</li>" for k, v in found["skipped"].items()
    )
    file.with_name(file.name + ".review.json").write_text(
        json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    page = file.with_name(file.name + ".review.html")
    page.write_text(
        '<!doctype html><meta charset="utf-8">'
        f"<title>Review: {esc(file.name)}</title><style>"
        "body{font:16px system-ui;margin:2rem;background:#f4f4f4}"
        "main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:1rem}"
        "article{background:#fff;padding:.5rem}img{width:100%}</style>"
        f"<h1>Review: {esc(file.name)}</h1>"
        f"<h2>Found</h2><ul>{rows or '<li>nothing</li>'}</ul>"
        + (f"<h2>Not checked</h2><ul>{skipped}</ul>" if skipped else "")
        + f"<main>{''.join(cards)}</main>",
        encoding="utf-8",
    )
    return page


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="urdido review",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("file", type=Path, help="the MP4 to review")
    p.add_argument(
        "--with", dest="inputs", type=Path, help="a JSON of its segments and takes"
    )
    a = p.parse_args(argv)
    from urdido.errors import Refused

    if not a.file.is_file():
        raise Refused(f"review: {a.file} is not there")
    inputs = json.loads(a.inputs.read_text("utf-8")) if a.inputs else {}
    found = review(a.file, inputs)
    page = sheet(a.file, found)
    for row in found["findings"]:
        at = f" at {row['at']:.2f} s" if row["at"] is not None else ""
        print(f"review: {row['check']}{at}: {row['what']}")
    for name, why in found["skipped"].items():
        print(f"review: not checked, {name}: {why}")
    print(f"review: {len(found['findings'])} found; {page}")
    return 1 if found["findings"] else 0
