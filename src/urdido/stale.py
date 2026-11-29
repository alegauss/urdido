"""UR64: which built cuts are older than their inputs.

Every passing build writes its cut's stamp under `<parts>/stamps/`
(`Project.write_stamp`): each declaration and source file the cut was built from
(takes, recordings, footage, the bed), with its hash. A cut whose files changed since,
or are gone, is stale: `urdido check` names it, so a Short cut before its scenes were
filmed again is not published by mistake while the long cut is current.
"""

from __future__ import annotations

import json
from pathlib import Path


def stamps(parts: Path) -> list[Path]:
    folder = parts / "stamps"
    return sorted(folder.glob("*.json")) if folder.is_dir() else []


def stale(parts: Path, name: str) -> list[str]:
    """Each stamped cut of `name` whose inputs changed since it was built, with the
    first files that changed."""
    from urdido.cache import file_hash

    found = []
    for stamp in stamps(parts):
        if not stamp.name.startswith(f"{name}."):
            continue
        try:
            record = json.loads(stamp.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            found.append(f"{stamp.name}: unreadable stamp; build the cut again")
            continue
        changed = []
        for row in record.get("inputs", []):
            file = Path(row["file"])
            if not file.is_file():
                changed.append(f"{file.name} (gone)")
            elif file_hash(file) != row["sha256"]:
                changed.append(file.name)
        if changed:
            shown = ", ".join(changed[:3]) + (
                f" and {len(changed) - 3} more" if len(changed) > 3 else ""
            )
            found.append(
                f"{record.get('cut')} ({record.get('language')}), built "
                f"{record.get('built')}, is older than its inputs: {shown}"
            )
    return found


def stamp_of(parts: Path, name: str, language: str, cut: str) -> Path:
    return parts / "stamps" / f"{name}.{language}.{cut.replace(':', '-')}.json"


def current(parts: Path, name: str, language: str, cut: str) -> bool:
    """Whether a cut was built from today's inputs and its outputs are still there: what
    `urdido build --cut all` skips."""
    from urdido.cache import file_hash

    try:
        record = json.loads(stamp_of(parts, name, language, cut).read_text("utf-8"))
    except (OSError, ValueError):
        return False
    outputs = record.get("outputs") or []
    if not outputs or not all(Path(f).is_file() for f in outputs):
        return False
    return all(
        Path(row["file"]).is_file() and file_hash(Path(row["file"])) == row["sha256"]
        for row in record.get("inputs", [])
    )


def parts_of(document: dict, path: Path) -> tuple[Path, str] | None:
    """The build's parts folder and the video's name, from a declaration."""
    from urdido.declaration import setting
    from urdido.project import roots_of

    here = path.resolve().parent
    try:
        roots = roots_of(here, document)
    except Exception:  # a root the environment holds: the build reports it
        return None
    name = (document.get("video") or {}).get("name")
    if not name or "video" not in roots:
        return None
    return Path(roots["video"]) / setting(document, "output", "parts"), name


def of_declaration(document: dict, path: Path) -> list[str]:
    """The stale cuts of the video a declaration builds, read from its output folder."""
    found = parts_of(document, path)
    return stale(*found) if found else []


def full_cut_stale(document: dict, path: Path, language: str) -> bool:
    """Whether the long cut was stamped and its inputs changed since: the Shorts cut
    from its plan would be older than its scenes."""
    found = parts_of(document, path)
    if not found:
        return False
    parts, name = found
    stamp = stamp_of(parts, name, language, "full")
    return stamp.is_file() and not current(parts, name, language, "full")
