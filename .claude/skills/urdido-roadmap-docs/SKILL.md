---
name: urdido-roadmap-docs
description: The per-task end-user documentation rule for urdido - every task that ships a user-facing change updates its page in site/docs (served at alegauss.com/urdido/docs) and its COVERAGE.md row in the same commit - plus the block-completion sweep across the docs, the site and the README. Use whenever a roadkeep task ships (by hand, under execute-roadkeep-tasks or /loop), when a command, a declaration key, a check or an extra is added or changed, or when a block's last task ships. Trigger words: ship, feature, nova funcionalidade, docs, documentação, COVERAGE.md, site/docs, block completes.
---

# Every feature ships with its page

Copied from Shio's `shio-roadmap-docs`, its end-user documentation half. The roadmap
mechanics (the governed files, `add`, `ship`, one task one commit through
`run-commit.cmd`) are roadkeep's and `CLAUDE.md`'s; this skill adds what the docs need.

The end-user documentation is the Astro Starlight area in this repository:

```text
site/docs/src/content/docs/
```

**The gate is `COVERAGE.md`** beside the pages: every shipped feature cluster maps to a page
with an anchor (✅), a page that only names it (🧩), or a 🔒 row saying why it has no page.
A shipped feature with no row is a visible defect, not a habit nobody kept.

## Every time a task ships

After `ship`, and before `run-commit.cmd`:

1. **Is it user-facing?** Would someone *using* urdido (writing a declaration, running a
   command, reading a refusal, installing an extra) do something differently because this
   shipped? If **no** (a refactor, a lint, a test, the site's own code), it gets no page.
   Don't invent thin pages for internal work.
2. **If yes, find its home.** Most features extend an existing page (a new section or
   anchor): a command goes in its guide and in `reference/cli.md`; a check in
   `concepts/checks.md`; a source kind's key in `concepts/source-kinds.md`; an extra in
   `reference/extras.md`. A declaration key needs no hand edit: the reference is generated
   (`urdido check --reference > docs/specs/declaration.md`). A new page only for a surface
   genuinely new and sizeable, with a sidebar row and a card on `index.mdx`.
3. **Write for the user, not the commit.** What the feature does and how to use it: the
   command, its flags, the keys, an example. Not a changelog, never `IMPROVEMENTS.md` prose
   pasted. Check every flag against `--help`. Write it with the `urdido-docs-write` skill.
4. **Record the verdict in `COVERAGE.md`**: the page and anchor (✅ / 🧩), or the 🔒 row
   saying why there is no page. "Internal" is a row, not a silence.
5. **Run the docs gates** (`cd site && npm test`, `npm run build`) with the project's.
6. **Keep the consumer skill in step.** A changed command or key also changes
   `skills/urdido/SKILL.md` (CLAUDE.md, "The consumer skill").

**The page, the COVERAGE row and the code go in the task's own commit**: one task, one
`run-commit.cmd -m "<title> (<id>)" -- <paths>`, with `site/docs/...` among the paths.

## When a block completes: the sweep

A per-task edit keeps a *page* honest; the landing texts describe a *block*. When `ship`
reports the block has nothing open (`block_list` says so; never infer it), one more unit
of work follows, in this order:

1. **The docs area.** Every COVERAGE row the block touched resolves to ✅ / 🧩 / 🔒, and
   `index.mdx` and the section a reader starts from still describe the product.
2. **The site** (`site/src/content.ts`), only if the block changed a claim it makes: a
   step, a kind, a check, the install line. Every claim on the site is about a real
   surface.
3. **The root `README.md`**: the install, the extras table, the Python calls.
4. One commit: `run-commit.cmd -m "docs(block-<x>): <ascii title>" -- <paths>`.

The sweep is not a rewrite of shipped pages and not a place for rationale: it says what
the reader can now do.
