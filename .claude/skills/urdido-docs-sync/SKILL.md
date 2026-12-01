---
name: urdido-docs-sync
description: Validate that urdido's end-user documentation (site/docs, served at alegauss.com/urdido/docs) is in sync with the code, and report or file every drift. Runs the docs gates (style, links, sidebar, COVERAGE citations), a reverse code-to-docs report (commands and extras no page names, COVERAGE rows still 🧩), then a judgment pass over what no instrument reads (flags, defaults, limits, behaviour described in prose, features shipped since a page was last touched). Use when asked to check, audit, validate or sync the docs against the code, before a release, after a block completes, or when a docs page is suspected stale. Trigger words: docs sync, documentação, site/docs, stale docs, COVERAGE.md, docs drift.
---

# Is site/docs in sync with the code?

The pages live in `site/docs/src/content/docs/`, with `COVERAGE.md` beside them (excluded
from the collection). Writing a page and recording its COVERAGE verdict is
`urdido-roadmap-docs`'s job; **this skill only measures**, then fixes or files what it
measured. Copied from Shio's `shio-docs-sync`.

Run from the repo root. Three passes, in this order, because each is cheaper and more
certain than the next.

## Pass 1: the gates (docs -> docs, mechanical)

```sh
cd site && npm test
```

`docs-style.test.mjs` (the style rules) and `docs-links.test.mjs` (every
`/urdido/docs/...` link and `#anchor` resolves, every page is in the sidebar, every
COVERAGE citation exists). Then `python tools/gate.py`, whose `test_quickstart.py` reads
the pages for internal ids and the tutorial's files, and whose `test_declaration.py` holds
`docs/specs/declaration.md` to the schema. A red here is a confirmed drift: start with it.

## Pass 2: the reverse report (code -> docs, mechanical)

```sh
node .claude/skills/urdido-docs-sync/docs-sync-report.mjs          # add --json or --strict
```

The gates are blind in this direction: something the product **has** and no page
mentions passes them. The report prints:

- the commands `urdido --help` lists that no page names as `urdido <command>`;
- the extras `pyproject.toml` declares that no page names;
- the COVERAGE rows still 🧩 (named, not yet explained).

`--strict` exits 1 on any command or extra gap; the default is 0.

## Pass 3: what only a reader can judge

No instrument reads meaning. Spend the reading where drift is likely:

1. **What shipped since the page was last touched.** `git log -1 --format=%cs -- <page>`
   gives the page's date; `git log --since=<date> --oneline -- src/urdido/<module>` lists
   the commits it may not know about. A `feat:` there with no COVERAGE row, or a row
   pointing at an anchor that does not describe it, is drift.
2. **Flags and arguments.** For each command a page shows, compare with
   `urdido <command> --help`. A name check passes a wrong flag.
3. **Keys, defaults and limits.** Compare with `docs/specs/declaration.md` (generated from
   the schema) and the module that reads the key.
4. **Checks described in prose.** `concepts/checks.md` claims what is refused; each claim
   is a module's refusal (`src/urdido/*.py`). Read the refusal, not memory.

## Classify, then act

| Verdict | Action |
|---|---|
| **Drift**: the page is wrong or silent about something a user would do differently | Fix it if the user asked for fixes; otherwise **file a task** |
| **Deliberately internal** | A 🔒 row in `COVERAGE.md` if the cluster has none |
| **False positive** of the report | Note it; if it recurs, fix the report |

**Filing:** prove the gap with a command first (a grep with zero hits, a `--help`), never
from reading alone. Search the backlog before adding (`mcp__roadkeep__list`,
`mcp__roadkeep__section_find`), then `mcp__roadkeep__add` under the block
`urdido-roadmap-docs` names for documentation, one task per page or coherent cluster.

**Fixing:** follow `urdido-roadmap-docs` (write for the user, fold into the closest page,
update the COVERAGE row) with `urdido-docs-write`. Then re-run Pass 1 and Pass 2; a fix
that leaves its gap in the report is not done.

## Report back

One table per pass: what was checked (the counts each tool prints), what failed, the
verdict per gap, and what was fixed or filed (task ids). State plainly what was **not**
checked.
