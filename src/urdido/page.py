"""A page film made from the quotes a video declares (UR53).

    urdido page <video.toml>                 every declared page scene
    urdido page <video.toml> --scene post    one of them

Nothing on screen is drawn by hand: the page is the published one, opened in a browser,
each quoted sentence found by its words, brought mid-screen and highlighted, line by
line, then held. A page that no longer prints a sentence stops the film, so a quote
that drifted from its source is never filmed:

    [page]
    viewport = [1920, 1080]                  # the film's size (the default)

    [page.scenes.post]
    url = "https://example.org/the-post"
    find = ["The first sentence quoted.", "The second one."]
    hold = 2.5                               # seconds on each highlighted quote
    within = "p, li, blockquote"             # where the sentences are looked for
    color = "rgba(255,200,40,.45)"           # the highlighter

    [[record.step]]
    name = "page"
    command = ["urdido", "page", "video.toml"]
    makes = ["footage/page/post.webm"]

Each scene is written as a visit (`<work>/page/<scene>.web.toml`) and filmed by the
provider's web capture into `<footage>/page/<scene>.webm`, the `page:<scene>` shot an
explainer's shots file names.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from pathlib import Path

from urdido.errors import DeclarationError, Refused

VIEWPORT = [1920, 1080]
HOLD = 2.5
#: Seconds on the page's top before the first quote is looked for.
OPENING = 1.0


def scenes_of(spec: dict) -> dict[str, dict]:
    """The declared page scenes, each with a URL and at least one sentence."""
    scenes = spec.get("scenes") or {}
    if not scenes:
        raise DeclarationError("page: [page] declares no [page.scenes.<name>]")
    for name, scene in scenes.items():
        scene = scene or {}
        if not isinstance(scene.get("url"), str) or not scene["url"].strip():
            raise DeclarationError(f"page: [page.scenes.{name}] needs the page's url")
        quotes = scene.get("find")
        if not (
            isinstance(quotes, list)
            and quotes
            and all(isinstance(q, str) and q.strip() for q in quotes)
        ):
            raise DeclarationError(
                f"page: [page.scenes.{name}] find is a list of the sentences quoted"
            )
    return scenes


def _string(value: str) -> str:
    """A TOML basic string (JSON's escapes are TOML's)."""
    return json.dumps(value, ensure_ascii=False)


def visit(scene: dict, out: str, viewport: list[int]) -> str:
    """The visit a page scene is filmed from: the page, then each sentence found,
    highlighted and held."""
    hold = scene.get("hold", HOLD)
    lines = [
        "[web]",
        f"url = {_string(scene['url'])}",
        f"viewport = [{int(viewport[0])}, {int(viewport[1])}]",
        f"out = {_string(out)}",
        "",
        "[[step]]",
        f"hold = {OPENING}",
    ]
    for n, sentence in enumerate(scene["find"], 1):
        lines += ["", "[[step]]", f"find = {_string(sentence)}"]
        if scene.get("within"):
            lines.append(f"within = {_string(scene['within'])}")
        lines += [
            "",
            "[[step]]",
            f"highlight = {_string(sentence)}",
            f'name = "quote-{n}"',
        ]
        if scene.get("within"):
            lines.append(f"within = {_string(scene['within'])}")
        if scene.get("color"):
            lines.append(f"color = {_string(scene['color'])}")
        lines += ["", "[[step]]", f"hold = {float(hold)}"]
    return "\n".join(lines) + "\n"


def footage_of(document: dict, here: Path) -> Path:
    """The footage folder the explainer reads, resolved as the build resolves it."""
    from urdido.cards.html import resolve
    from urdido.declaration import setting
    from urdido.project import roots_of

    declared = setting(document, "source", "footage")
    path = Path(resolve(declared, roots_of(here, document, env=os.environ)))
    return path if path.is_absolute() else here / path


def capture(declaration: Path, only: str | None = None) -> list[Path]:
    """Film the declared page scenes; returns the films written."""
    from urdido import providers

    document = tomllib.loads(declaration.read_text(encoding="utf-8-sig"))
    spec = document.get("page")
    if not spec:
        raise DeclarationError(f"page: {declaration.name} declares no [page]")
    here = declaration.resolve().parent
    scenes = scenes_of(spec)
    if only is not None:
        if only not in scenes:
            raise DeclarationError(
                f"page: no scene {only}; the scenes are {', '.join(scenes)}"
            )
        scenes = {only: scenes[only]}
    folder = footage_of(document, here) / "page"
    try:
        folder.resolve().relative_to(here)
    except ValueError:
        raise DeclarationError(
            f"page: the footage folder {folder} is outside the video's folder, where "
            "the capture writes"
        ) from None
    work = providers.work_dir(here, "page")
    work.mkdir(parents=True, exist_ok=True)
    made = []
    for name, scene in scenes.items():
        out = folder / f"{name}.webm"
        before = out.stat().st_mtime_ns if out.exists() else None
        planned = work / f"{name}.web.toml"
        relative = out.resolve().relative_to(here).as_posix()
        planned.write_text(
            visit(scene, relative, spec.get("viewport", VIEWPORT)),
            encoding="utf-8",
            newline="",
        )
        providers.capture_web(here, planned.resolve().relative_to(here).as_posix())
        if not out.is_file() or out.stat().st_mtime_ns == before:
            raise Refused(
                f"page: the capture wrote no {relative} for [page.scenes.{name}]",
                "read the capture's answer above; a sentence the page no longer "
                "prints stops the film",
            )
        print(f"[{name}] {relative}: {len(scene['find'])} quote(s)")
        made.append(out)
    return made


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="urdido page",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("declaration", help="the video's .toml")
    p.add_argument("--scene", help="film one scene")
    a = p.parse_args(argv)
    for film in capture(Path(a.declaration), a.scene):
        print(f"page: {film}", file=sys.stderr)
    return 0
