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


def of_declaration(document: dict, path: Path) -> list[str]:
    """The stale cuts of the video a declaration builds, read from its output folder."""
    from urdido.declaration import setting
    from urdido.project import roots_of

    here = path.resolve().parent
    try:
        roots = roots_of(here, document)
    except Exception:  # a root the environment holds: the build reports it
        return []
    name = (document.get("video") or {}).get("name")
    if not name or "video" not in roots:
        return []
    parts = Path(roots["video"]) / setting(document, "output", "parts")
    return stale(parts, name)
