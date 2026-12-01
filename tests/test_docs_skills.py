"""Every feature ships with its page, and the skills that say so are reachable (UR107).

A skill nobody is routed to is the defect the docs practice exists to fix, so this
holds the wiring an agent depends on: the three docs skills exist, the writing skill
applies the shared `docs-writing` and names every gate, the roadmap skill names
COVERAGE.md, and CLAUDE.md sends a shipping task to them.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".claude" / "skills"


def _read(path):
    return path.read_text(encoding="utf-8")


def test_the_docs_write_skill_applies_the_shared_one_and_names_every_gate():
    skill = _read(SKILLS / "urdido-docs-write" / "SKILL.md")
    assert "name: urdido-docs-write" in skill
    assert "docs-writing" in skill
    for gate in (
        "docs-style.test.mjs",
        "docs-links.test.mjs",
        "npm run build",
        "tools/gate.py",
        "docs-sync-report.mjs",
    ):
        assert gate in skill, gate
    assert "site/docs/src/content/docs/" in skill


def test_the_roadmap_docs_skill_makes_a_shipped_feature_update_its_page():
    skill = _read(SKILLS / "urdido-roadmap-docs" / "SKILL.md")
    assert "name: urdido-roadmap-docs" in skill
    assert "COVERAGE.md" in skill
    assert "urdido-docs-write" in skill
    assert "same commit" in skill


def test_the_docs_sync_skill_and_its_report_exist():
    skill = _read(SKILLS / "urdido-docs-sync" / "SKILL.md")
    assert "name: urdido-docs-sync" in skill
    assert (SKILLS / "urdido-docs-sync" / "docs-sync-report.mjs").is_file()


def test_claude_md_sends_a_shipping_task_to_the_docs_skills():
    guide = _read(ROOT / "CLAUDE.md")
    for name in ("urdido-roadmap-docs", "urdido-docs-write", "urdido-docs-sync"):
        assert name in guide, name
    assert "same commit" in guide


def test_the_lints_and_the_coverage_matrix_are_where_the_skills_say():
    assert (ROOT / "site" / "scripts" / "docs-style.test.mjs").is_file()
    assert (ROOT / "site" / "scripts" / "docs-links.test.mjs").is_file()
    coverage = ROOT / "site" / "docs" / "src" / "content" / "docs" / "COVERAGE.md"
    assert "](./" in _read(coverage)
    assert '"test"' in _read(ROOT / "site" / "package.json")
