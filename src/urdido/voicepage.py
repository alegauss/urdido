"""One page to review a cut's voice, sentence by sentence (UR91).

    urdido voice <video.toml> --language pt-BR

Judging the voice meant rebuilding the same state from scattered files every round:
each take's word times, its retakes, the plan and frames pulled one by one. This reads
the last plan of the cut (`urdido build --plan` writes it) and writes, beside the cut,
`review/voice.<language>.html` for a person and `review/voice.<language>.json` for an
agent. For every sentence of every take placed:

- the text and what was heard, a word the hearing refused, missed or added marked;
- the waveform and the pitch curve, and its range, rate, closing fall and last word's
  pace (`urdido.prosody`);
- the take kept, its scores and the takes it beat, where a best-of ledger is beside it
  (`<take>.takes.json`, UR90);
- its second on the cut's timeline and the pause before it.

Where a shot pins a footage moment to a word (UR84) and the cut is built, the frame the
cut shows at that word is drawn beside it.
"""

from __future__ import annotations

import argparse
import html
import json
import subprocess
from pathlib import Path

from urdido import heard, keywords, media, prosody
from urdido.sources.model import RecordingRefused

#: Seconds each column of a waveform stands for.
BIN = 0.02


def placed(data: dict, language: str) -> list[dict]:
    """The takes a plan places, as `{take, file, at, length, text}`, in order."""
    if data.get("spoken"):
        return [
            {"take": Path(t["file"]).stem, **t}
            for t in data["spoken"].get(language) or []
        ]
    return [
        {
            "take": s["take"],
            "file": s["file"],
            "at": s["voice_at"],
            "length": s["voice"],
            "text": s["text"],
        }
        for s in data.get("segments") or []
    ]


def pinned(data: dict) -> list[dict]:
    """The seconds of the cut where a shot shows its footage moment on its word."""
    out = []
    for shot in data.get("shots") or []:
        if "moment" not in shot:
            continue
        speed = shot.get("speed") or 1.0
        said = shot["start"] + (float(shot["moment"]) - shot["at"]) / speed
        word = shot["word"] if isinstance(shot["word"], str) else shot["word"]["text"]
        out.append({"src": shot["src"], "word": word, "at": round(said, 3)})
    return out


def ledger_of(file: Path) -> dict | None:
    folder = file.parent
    source = folder.parent if folder.name.startswith("tempo-") else folder
    try:
        return json.loads((source / f"{file.stem}.takes.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


def wave(pcm, start: float, end: float) -> list[int]:
    """The loudest sample of each `BIN` between two seconds, 0 to 100."""
    step = int(BIN * prosody.RATE)
    out = []
    for at in range(int(start * prosody.RATE), int(end * prosody.RATE), step):
        part = pcm[at : at + step]
        out.append(round(100 * max((abs(s) for s in part), default=0) / 32768))
    return out


def sentences(take: dict, script: dict, language: str) -> list[dict]:
    """A placed take's sentences with what was heard, their measures and curves."""
    file = Path(take["file"])
    try:
        words = keywords.word_record(file)
    except (RecordingRefused, ValueError, KeyError, OSError) as missing:
        return [{"sentence": take["text"], "unheard": str(missing)}]
    said = heard.compare(
        take["text"],
        words,
        (script.get("pronounce") or {}).get(language, {}),
        script.get("lexicon"),
        heard.level(script, language),
    )
    try:
        pcm = prosody.samples(str(file))
    except (OSError, subprocess.CalledProcessError) as unread:
        return [{"sentence": take["text"], "unheard": f"its samples: {unread}"}]
    rows = prosody.each(take["text"], words, str(file), pcm)
    ends = [*(r["at"] for r in rows[1:]), words[-1]["end"] + 0.01]
    out = []
    for row, until in zip(rows, ends, strict=True):
        own = [w for w in words if row["at"] <= w["start"] < until]
        end = own[-1]["end"] if own else row["at"]
        marks = [
            {"status": status, **found}
            for status in ("refused", "missing", "added")
            for found in said.get(status) or []
            if row["at"] <= float(found.get("second", found.get("at", -1))) < until
        ]
        out.append(
            {
                **row,
                "heard": " ".join(w["text"] for w in own),
                "marks": marks,
                "start": round(take["at"] + row["at"], 3),
                "end": round(take["at"] + end, 3),
                "wave": wave(pcm, row["at"], end),
                "pitch": [
                    [round(t - row["at"], 2), round(hz)]
                    for t, hz in prosody.track(pcm, row["at"], end)
                ],
            }
        )
    return out


def review(data: dict, script: dict, language: str) -> dict:
    """The page's data: each take's sentences, the pause before each, the pins."""
    takes, last = [], None
    for take in placed(data, language):
        rows = sentences(take, script, language)
        for row in rows:
            if "start" in row:
                row["pause"] = (
                    round(row["start"] - last, 3) if last is not None else None
                )
                last = row["end"]
        takes.append(
            {
                "take": take["take"],
                "file": take["file"],
                "at": take["at"],
                "ledger": ledger_of(Path(take["file"])),
                "sentences": rows,
            }
        )
    return {"language": language, "takes": takes, "pins": pinned(data)}


def svg_wave(values: list[int]) -> str:
    if not values:
        return ""
    width = len(values) * 2
    bars = "".join(
        f'<rect x="{i * 2}" y="{50 - v / 2}" width="1.5" height="{max(v, 1)}"/>'
        for i, v in enumerate(values)
    )
    box = f'viewBox="0 0 {width} 100" preserveAspectRatio="none"'
    return f'<svg class="wave" {box}>{bars}</svg>'


def svg_pitch(points: list[list[float]], seconds: float) -> str:
    if len(points) < 2 or seconds <= 0:
        return ""
    low, high = prosody.LOW, prosody.HIGH
    line = " ".join(
        f"{100 * t / seconds:.1f},{100 - 100 * (hz - low) / (high - low):.1f}"
        for t, hz in points
    )
    return (
        '<svg class="pitch" viewBox="0 0 100 100" preserveAspectRatio="none">'
        f'<polyline points="{line}"/></svg>'
    )


def page(found: dict, title: str) -> str:
    esc = lambda value: html.escape(str(value), quote=True)  # noqa: E731
    parts = []
    for take in found["takes"]:
        ledger = take["ledger"]
        kept = ""
        if ledger:
            beat = [r for r in ledger["takes"] if not r["kept"]]
            kept = (
                f"<p class=kept>Kept: {esc(ledger['why'])}; it beat {len(beat)} "
                f"other take{'s' * (len(beat) != 1)}.</p>"
            )
        rows = []
        for row in take["sentences"]:
            if "unheard" in row:
                rows.append(
                    f"<li><b>{esc(row['sentence'])}</b> "
                    f"<i>{esc(row['unheard'])}</i></li>"
                )
                continue
            marks = "".join(
                f"<span class={esc(m['status'])}>{esc(m['status'])}: "
                f"{esc(m.get('word') or m.get('heard') or '')}</span>"
                for m in row["marks"]
            )
            pause = (
                "" if row["pause"] is None else f", {row['pause']:.2f} s after the last"
            )
            measures = ", ".join(
                f"{k} {row[k]}"
                for k in ("range", "rate", "fall", "pace")
                if row.get(k) is not None
            )
            rows.append(
                f'<li id="t{row["start"]:.2f}"><b>{esc(row["sentence"])}</b>'
                f"<p>Heard: {esc(row['heard'])} {marks}</p>"
                f"<p class=at>{row['start']:.2f}-{row['end']:.2f} s{pause}; "
                f"{esc(measures)}</p>{svg_wave(row['wave'])}"
                f"{svg_pitch(row['pitch'], row['end'] - row['start'])}</li>"
            )
        parts.append(
            f"<section><h2>{esc(take['take'])} at {take['at']:.2f} s</h2>"
            f"{kept}<ol>{''.join(rows)}</ol></section>"
        )
    pins = "".join(
        f'<figure><img src="{esc(p["image"])}" alt="{esc(p["word"])}">'
        f"<figcaption>{esc(p['src'])} on “{esc(p['word'])}” at {p['at']:.2f} s"
        "</figcaption></figure>"
        for p in found["pins"]
        if p.get("image")
    )
    return (
        '<!doctype html><meta charset="utf-8">'
        f"<title>Voice review: {esc(title)}</title><style>"
        "body{font:16px system-ui;margin:2rem;background:#f4f4f4;color:#222}"
        "section{background:#fff;padding:1rem;margin-bottom:1rem}li{margin:.8rem 0}"
        ".refused{color:#b00020;font-weight:600;margin-left:.5rem}"
        ".missing,.added{color:#a15c00;margin-left:.5rem}.at,.kept{color:#555}"
        "svg{display:block;width:100%;height:48px}.wave rect{fill:#4a6fa5}"
        ".pitch{margin-top:-48px}"
        ".pitch polyline{fill:none;stroke:#d2691e;stroke-width:.8}"
        "figure{display:inline-block;margin:0 1rem 1rem 0}img{width:320px}</style>"
        f"<h1>Voice review: {esc(title)}</h1>{''.join(parts)}"
        + (f"<section><h2>Pinned moments</h2>{pins}</section>" if pins else "")
    )


def write(found: dict, out: Path, name: str, cut: Path | None) -> Path:
    """The page and its data under `<out>/review/`, the pinned frames from the cut."""
    folder = out / "review"
    folder.mkdir(parents=True, exist_ok=True)
    language = found["language"]
    if cut is not None and cut.is_file():
        for n, pin in enumerate(found["pins"]):
            image = folder / f"voice-pin-{language}-{n:02d}.png"
            image.unlink(missing_ok=True)
            media.ffmpeg(
                [
                    "-ss",
                    f"{pin['at']:.3f}",
                    "-i",
                    str(cut),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=640:-2",
                    str(image),
                ]
            )
            if image.is_file():
                pin["image"] = image.name
    (folder / f"voice.{language}.json").write_text(
        json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    file = folder / f"voice.{language}.html"
    file.write_text(page(found, f"{name}.{language}"), encoding="utf-8")
    return file


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="urdido voice",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("declaration", type=Path, help="the video's .toml")
    p.add_argument("--language", required=True)
    a = p.parse_args(argv)
    from types import SimpleNamespace

    from urdido.build import Build
    from urdido.errors import Refused
    from urdido.export.resolve import resolved

    build = Build(
        a.declaration, SimpleNamespace(language=a.language, plan=True, cards=False)
    )
    plan_file = build.parts / f"{build.name}.{a.language}.plan.json"
    if not plan_file.is_file():
        raise Refused(
            f"voice: no plan at {plan_file}; run urdido build "
            f"{a.declaration} --language {a.language} --plan first"
        )
    text = plan_file.read_text("utf-8")
    for name, root in build.roots.items():
        text = text.replace(f"<{name}>", Path(root).as_posix())
    data = json.loads(text)
    script = build.load(build.decl["narration"]["script"])
    found = review(data, script, a.language)
    cut = Path(resolved(str(build.out / f"{build.name}.{a.language}.mp4"), build.roots))
    file = write(found, build.out, build.name, cut)
    count = sum(len(t["sentences"]) for t in found["takes"])
    print(f"voice: {count} sentences of {len(found['takes'])} takes; {file}")
    return 0
