"""Where polyweave ends and urdido begins (UR34): urdido asks polyweave only for media
primitives, and the checks page names each one a step uses."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "urdido"
CHECKS = ROOT / "site" / "docs" / "src" / "content" / "docs" / "concepts" / "checks.md"
CALL = re.compile(r'(?:operation|delegate)\(\s*"([a-z_]+\.[a-z_]+)"')
# The composition polyweave dropped for urdido (PW741), never to be asked for again.
COMPOSITION = {"video.library", "video.claims", "video.check", "video.cut"}


def called() -> set[str]:
    return {
        name
        for file in SRC.rglob("*.py")
        for name in CALL.findall(file.read_text(encoding="utf-8"))
    }


def test_every_primitive_urdido_calls_is_named_on_the_checks_page():
    table = CHECKS.read_text(encoding="utf-8").split(
        "## Which checks run through polyweave", 1
    )[1]
    named = set(re.findall(r"`([a-z_]+\.[a-z_]+)`", table.split("\n## ", 1)[0]))
    assert called(), "the seam's calls were not found"
    assert called() <= named, f"not on the checks page: {sorted(called() - named)}"
    assert named <= called(), f"named but never called: {sorted(named - called())}"


def test_a_check_polyweave_cannot_run_names_its_primitive(
    tmp_path, monkeypatch, capsys
):
    from urdido import providers, shorts

    monkeypatch.setattr(providers, "available", lambda: False)
    shorts.safe_area(tmp_path / "short.ass", tmp_path, None)
    assert "the safe area (video.safe_area) is unchecked" in capsys.readouterr().err


def test_urdido_never_asks_polyweave_to_compose():
    assert not called() & COMPOSITION
