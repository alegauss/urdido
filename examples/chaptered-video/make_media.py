"""Make the chaptered video's media: a recording, its chapters.json and two fonts.

    python examples/chaptered-video/make_media.py

Media is never versioned, so the example makes its own: a test pattern stands in for
the product's recording, and a chapters.json says where its two chapters are, as the
product's own run would write it. The fonts are plain boxes made with fontTools
(`pip install "urdido[cards]"`); a real video names its brand's font files.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LETTERS = [*range(0x20, 0x7F), *range(0xA0, 0x180), 0x2013, 0x2014, 0x2019, 0x2026]
CHAPTERS = {
    "record": True,
    "language": "en",
    "chapters": [
        {"title": "1. Open the page", "start": 0.5, "end": 5.5, "highlight": 3.0},
        {"title": "2. Search", "start": 6.0, "end": 11.5, "highlight": 9.0},
    ],
}


def font(path: Path, family: str) -> None:
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    def box():
        pen = TTGlyphPen(None)
        for x, y in ((50, 0), (50, 700), (550, 700), (550, 0)):
            (pen.lineTo if (x, y) != (50, 0) else pen.moveTo)((x, y))
        pen.closePath()
        return pen.glyph()

    names = [".notdef", *(f"uni{c:04X}" for c in LETTERS)]
    built = FontBuilder(1000, isTTF=True)
    built.setupGlyphOrder(names)
    built.setupCharacterMap({c: f"uni{c:04X}" for c in LETTERS})
    blank = TTGlyphPen(None).glyph()
    built.setupGlyf({n: blank if n in ("uni0020", "uni00A0") else box() for n in names})
    built.setupHorizontalMetrics({n: (600, 0) for n in names})
    built.setupHorizontalHeader(ascent=800, descent=-200)
    built.setupNameTable({"familyName": family, "styleName": "Regular"})
    built.setupOS2(
        sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200
    )
    built.setupPost()
    path.parent.mkdir(parents=True, exist_ok=True)
    built.save(str(path))


def main(folder: Path = HERE) -> int:
    recording = folder / "recording"
    recording.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", "testsrc2=size=1280x720:rate=30:duration=12",
         "-c:v", "libvpx", "-b:v", "1M", str(recording / "story.webm")],
        check=True,
    )  # fmt: skip
    (recording / "chapters.json").write_text(
        json.dumps(CHAPTERS, indent=2) + "\n", encoding="utf-8"
    )
    font(folder / "fonts" / "display.ttf", "Starter Display")
    font(folder / "fonts" / "text.ttf", "Starter Text")
    print(f"media made under {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE))
