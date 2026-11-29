"""A series of videos of one structure, expanded from a template and a data file (UR81).

    urdido expand <template.json> <items.json> --out <folder>
    urdido expand <template.json> <items-folder> --out <root> [--language pt-BR]

A data-driven show (a program of games, a list of products) has one structure for every
video: an opening, then per item a card, a line and a clip, then a closing. Writing a
storyboard by hand for each is why such a show was built outside urdido. The template
declares the structure once:

    {
      "script": {"voice": "...", "model": "...", "intro": {...}, "outro": {...}},
      "chapter": {"title": {"pt-BR": "{title}"}, "card": {"pt-BR": "{hook}"},
                  "result": {"pt-BR": "{line}"}},
      "storyboard": {"sources": {...}, "media": {...}},
      "scene": [{"id": "game-{n}", "title": "{title}", "kicker": "{studio}",
                 "source": "store", "asset": "{clip}"}],
      "result_scene": [...]
    }

and the data file lists the items, `{"items": [{"title": ..., "hook": ...}, ...]}` or a
bare list. Item `n` (from 1) becomes chapter `n`: its `chapter` filled in the script,
`scene` as the storyboard's `chapter-<n>` scene and `result_scene` as
`chapter-<n>-result`. Every `{field}` names a field of the item (`{n}` is its number);
an item lacking one is refused by its number and its field, before anything is written.
The files written are an ordinary script and storyboard, so `urdido check` and the
build hold them to every rule a hand-written one is held to.

Given a folder of item files, each becomes `<root>/<name>/`, its declaration written
from the template's `video` text (`{name}` is the item file's name) where the template
has one, and is expanded (and built, with `--language`) only when its data or the
template changed since it was last expanded; the others are named current.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from urdido.errors import DeclarationError

_FIELD = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


def filled(value, item: dict, n: int):
    """A template value with every `{field}` of the item put in, refusing one it lacks.
    A string that is exactly one field takes its value whole (a list, a number)."""
    if isinstance(value, dict):
        return {filled(k, item, n): filled(v, item, n) for k, v in value.items()}
    if isinstance(value, list):
        return [filled(v, item, n) for v in value]
    if not isinstance(value, str):
        return value
    fields = {**item, "n": n}

    def one(name: str):
        if name not in fields:
            label = item.get("title") or item.get("id") or ""
            raise DeclarationError(
                f"expand: item {n}{f' ({label})' if label else ''} has no {name}, "
                "which the template reads"
            )
        return fields[name]

    whole = _FIELD.fullmatch(value)
    if whole:
        return one(whole.group(1))
    return _FIELD.sub(lambda m: str(one(m.group(1))), value)


def items_of(data) -> list[dict]:
    items = data.get("items") if isinstance(data, dict) else data
    if not isinstance(items, list) or not items:
        raise DeclarationError("expand: the data file lists no items")
    if not all(isinstance(i, dict) for i in items):
        raise DeclarationError("expand: each item is a table of its fields")
    return items


def expand(template: dict, items: list[dict]) -> tuple[dict, dict]:
    """The script and the storyboard a template and its items make."""
    for key in ("script", "chapter", "storyboard", "scene"):
        if key not in template:
            raise DeclarationError(f"expand: the template declares no {key}")
    script = json.loads(json.dumps(template["script"]))
    storyboard = json.loads(json.dumps(template["storyboard"]))
    script["chapters"] = {}
    storyboard["scenes"] = dict(storyboard.get("scenes") or {})
    for n, item in enumerate(items, 1):
        script["chapters"][str(n)] = filled(template["chapter"], item, n)
        storyboard["scenes"][f"chapter-{n}"] = filled(template["scene"], item, n)
        if "result_scene" in template:
            storyboard["scenes"][f"chapter-{n}-result"] = filled(
                template["result_scene"], item, n
            )
    return script, storyboard


def write(out: Path, script: dict, storyboard: dict) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, document in (("script.json", script), ("storyboard.json", storyboard)):
        file = out / name
        file.write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        written.append(file)
    return written


STAMP = "expanded.json"


def digest(template: Path, items: Path) -> str:
    import hashlib

    return hashlib.sha256(
        template.read_bytes() + b"\0" + items.read_bytes()
    ).hexdigest()


def one_video(template_file: Path, items_file: Path, out: Path) -> Path | None:
    """Expand one item file into `out` and stamp it; returns its declaration, written
    from the template's `video` text, or None where the template has none."""
    template = json.loads(template_file.read_text(encoding="utf-8-sig"))
    items = items_of(json.loads(items_file.read_text(encoding="utf-8-sig")))
    script, storyboard = expand(template, items)
    write(out, script, storyboard)
    declaration = None
    if isinstance(template.get("video"), str):
        declaration = out / "video.toml"
        declaration.write_text(
            template["video"].replace("{name}", items_file.stem), encoding="utf-8"
        )
    stamp = {"digest": digest(template_file, items_file), "items": len(items)}
    (out / STAMP).write_text(json.dumps(stamp) + "\n", encoding="utf-8")
    return declaration


def current(template_file: Path, items_file: Path, out: Path) -> bool:
    try:
        stamp = json.loads((out / STAMP).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return stamp.get("digest") == digest(template_file, items_file)


def series(
    template: Path, folder: Path, out: Path, language: str | None = None, build=None
) -> dict[str, str]:
    """UR81: every item file of a folder, each expanded into `out/<name>/` (and built,
    with `language`) when its data or the template changed since its last expansion."""
    if build is None:
        from urdido.build import make as build
    done = {}
    for items_file in sorted(folder.glob("*.json")):
        target = out / items_file.stem
        if current(template, items_file, target):
            done[items_file.stem] = "current"
            continue
        declaration = one_video(template, items_file, target)
        if language and declaration is not None:
            build(declaration, language)
            done[items_file.stem] = "built"
        else:
            done[items_file.stem] = "expanded"
    return done


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="urdido expand",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("template", type=Path, help="the series' template.json")
    p.add_argument("items", type=Path, help="one video's data file, or a folder")
    p.add_argument(
        "--out", type=Path, required=True, help="where the files are written"
    )
    p.add_argument("--language", help="with a folder: build each changed video too")
    a = p.parse_args(argv)
    if a.items.is_dir():
        for name, state in series(a.template, a.items, a.out, a.language).items():
            print(f"expand: {name} {state}")
        return 0
    template = json.loads(a.template.read_text(encoding="utf-8-sig"))
    items = items_of(json.loads(a.items.read_text(encoding="utf-8-sig")))
    script, storyboard = expand(template, items)
    for file in write(a.out, script, storyboard):
        print(f"expand: {file} ({len(items)} items)")
    return 0
