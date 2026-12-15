"""`urdido build <video.toml>`: a product video built from its declaration (VM17).

    urdido build demo/video.toml --language pt-BR [--project]
    urdido build demo/video.toml --language pt-BR --cut chapter:2 [--vertical]
    urdido build demo/developer.toml --language en
    urdido build promo/video.toml --language pt-BR [--cut short:c1]
    urdido build promo/video.toml --language pt-BR --cut all   # every cut not current
    ... --plan     stop once the timeline is decided, nothing encoded past it
    ... --cards    draw the cards alone, as previews, and stop

The declaration names the video's sources (one chaptered recording, or scene clips), its
narration, its cards' theme and words, its music, its cuts and where it publishes. Paths
in it are relative to its folder or start at a root it declares (UR22):

    [roots]
    plugin = "../../product/plugin"   # relative to the declaration
    shio = "$SHIO_HOME"                            # or an environment variable it names

    [output]
    folder = "video"           # the default; `parts` defaults to "parts" in it

`<root>` is the declaration's folder, `<video>` the output folder and `<recordings>` the
folder's recordings/ unless declared; no other root exists unless declared. `--root
NAME=PATH` replaces one for a single run (a check building against scratch copies).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from urdido import cache
from urdido.errors import Refused
from urdido.pipelines.chaptered import Chaptered
from urdido.pipelines.explainer import Explainer
from urdido.pipelines.rendered import Rendered
from urdido.pipelines.scenes import Scenes
from urdido.project import NEWLINE, TAB, Project, roots_of  # noqa: F401


class Build(Scenes, Chaptered, Explainer, Rendered):
    """The pipelines, on the loaded declaration (`urdido.project`)."""


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="urdido build",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("declaration", help="the video's .toml")
    p.add_argument(
        "--language",
        required=True,
        help="the video's language, as its narration names it",
    )
    p.add_argument(
        "--cut",
        default="full",
        help="full, chapter:<n>, short:<c>, or all (every cut, the current ones "
        "skipped)",
    )
    p.add_argument(
        "--vertical",
        action="store_true",
        help="the 9:16 cut of a chapter, from its own recording",
    )
    p.add_argument(
        "--project", action="store_true", help="also the DaVinci Resolve project"
    )
    p.add_argument(
        "--cards",
        action="store_true",
        help="draw the cards alone, as previews, and stop",
    )
    p.add_argument(
        "--plan", action="store_true", help="stop once the timeline is decided"
    )
    p.add_argument(
        "--refresh-screens", action="store_true", help="take the store's pages again"
    )
    p.add_argument(
        "--revision",
        help="keep an immutable package under this revision (overrides video.revision)",
    )
    p.add_argument(
        "--preview",
        help="illustrated motion review: take:NAME, beat:ID, cue:TAKE:PHRASE or "
        "time:START:END",
    )
    p.add_argument(
        "--context-before",
        type=float,
        default=0,
        help="seconds before the preview selection",
    )
    p.add_argument(
        "--context-after",
        type=float,
        default=0,
        help="seconds after the preview selection",
    )
    p.add_argument(
        "--preview-occurrence",
        type=int,
        help="1-based spoken-cue occurrence when the phrase repeats",
    )
    p.add_argument(
        "--root",
        dest="roots",
        action="append",
        metavar="NAME=PATH",
        help="replace a root for this run (video, recordings, a declared one); "
        "repeatable",
    )
    p.add_argument(
        "--progress",
        choices=["human", "json", "off"],
        default="human",
        help="live stage events: human on stderr or JSONL on stdout; also saved "
        "beside the build parts",
    )
    a = p.parse_args(argv)
    return run(Build(Path(a.declaration), a), a)


#: What `make` passes for an option it is not given: the command line's defaults.
OPTIONS = {
    "cut": "full",
    "vertical": False,
    "project": False,
    "cards": False,
    "plan": False,
    "refresh_screens": False,
    "revision": None,
    "preview": None,
    "context_before": 0.0,
    "context_after": 0.0,
    "preview_occurrence": None,
    "progress": "human",
    "roots": None,
}


def make(declaration: str | Path, language: str, **options) -> int:
    """Build a video from its declaration, as `urdido build` does (UR49).

    The options are the command line's, by keyword (`cut="chapter:2"`, `plan=True`,
    `progress="off"`); an unknown one is refused by name. Returns 0 when the build
    passed its checks, and raises `urdido.UrdidoError` when it is refused."""
    unknown = sorted(set(options) - set(OPTIONS))
    if unknown:
        raise TypeError(
            f"urdido.make: no option {', '.join(unknown)}; it takes "
            f"{', '.join(OPTIONS)}"
        )
    args = argparse.Namespace(
        declaration=str(declaration), language=language, **{**OPTIONS, **options}
    )
    return run(Build(Path(declaration), args), args)


def cuts_of(build: Build) -> list[str]:
    """UR64: the cuts a source kind builds, so a `--cut` it does not know is refused by
    name rather than built as the full cut."""
    kind = build.decl["source"]["kind"]
    if kind == "chaptered":
        count = build.decl["source"].get("chapters")
        return ["full", *(f"chapter:{n}" for n in range(1, int(count or 0) + 1))]
    if kind == "scenes":
        declared = (build.decl.get("shorts") or {}).get("declaration")
        if declared and set(build.decl.get("shorts") or {}) == {"declaration"}:
            keys = (build.load(declared).get("cuts") or {}).keys()
            return ["full", *(f"short:{key.lower()}" for key in keys)]
    return ["full"]


def refuse_cut(build: Build, a: argparse.Namespace) -> None:
    if a.cut == "all":
        drafting = [
            flag
            for flag, on in (
                ("--plan", a.plan),
                ("--cards", a.cards),
                ("--preview", a.preview),
                ("--vertical", a.vertical),
                ("--revision", a.revision),
            )
            if on
        ]
        if drafting:
            raise Refused(
                f"urdido build: --cut all builds every cut whole; drop {drafting[0]}"
            )
        return
    known = cuts_of(build)
    cut = a.cut if not a.cut.startswith("short:") else a.cut.lower()
    if cut not in known:
        raise Refused(
            f"urdido build: a {build.decl['source']['kind']} video has no cut {a.cut}; "
            f"it builds {', '.join(known)}"
        )


def every_cut(build: Build, a: argparse.Namespace) -> int:
    """UR64: `--cut all`, each cut the source builds (the long one first, then each
    chapter or Short), a cut whose stamp is current skipped and named as such."""
    from urdido import stale
    from urdido.declaration import shorts_cutter

    result = 0
    rebuilt = set()
    for cut in cuts_of(build):
        if stale.current(build.parts, build.name, build.language, cut):
            print(f"{cut}: current, built from today's inputs")
            continue
        one = argparse.Namespace(**{**vars(a), "cut": cut})
        made = run(Build(Path(a.declaration), one), one)
        print(f"{cut}: built" if made == 0 else f"{cut}: refused ({made})")
        result = result or made
        if made == 0:
            rebuilt.add(cut)
    if (
        shorts_cutter(build.decl.get("shorts") or {}) == "urdido shorts"
        and "full" in rebuilt
    ):
        # The Shorts an explainer declares are cut from the long cut just rebuilt.
        from urdido import shorts

        made = shorts.main([str(a.declaration), "--language", build.language])
        print("shorts: cut" if made == 0 else f"shorts: refused ({made})")
        result = result or made
    return result


def run(build: Build, a: argparse.Namespace) -> int:
    """The build `main` and `make` share, on a loaded declaration."""
    kind = build.decl["source"]["kind"]
    if a.preview and kind != "illustrated":
        raise Refused("--preview requires an illustrated source")
    refuse_cut(build, a)
    if a.cut == "all":
        return every_cut(build, a)
    from urdido import progress, textcheck
    from urdido.cards.render import DECLARED
    from urdido.safety import configured

    DECLARED.set((build.decl.get("cards") or {}).get("channel"))
    with (
        progress.configured(
            build.parts / f"progress.{build.language}.jsonl", mode=a.progress
        ),
        cache.configured(
            build.parts / f"cache.{build.language}.json",
            enabled=kind == "illustrated" and not a.plan,
            roots=build.roots,
        ),
        textcheck.configured(
            build.decl.get("text_checks", {}),
            build.language,
            enabled=kind == "illustrated",
        ),
        configured(build.decl.get("captions", {}).get("safe_area", {})),
    ):
        with progress.unit("assembly", f"{build.name}.{build.language}:{a.cut}"):
            from urdido.pipelines import pipeline

            result = pipeline(build, kind)()
        if result == 0:
            with progress.unit("declarations", "input hashes"):
                build.write_inputs()
            if not (a.plan or a.cards or a.preview):
                cut = a.cut + ("-vertical" if a.vertical else "")
                with progress.unit("declarations", f"stamp {cut}"):
                    build.write_stamp(cut)
        if result == 0 and build.revision:
            with progress.unit("package", "revision"):
                print(build.revision.complete(build.checked))
    return result
