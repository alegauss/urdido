---
name: urdido-docs-write
description: How to write or change a page of urdido's end-user documentation (site/docs, Astro Starlight, served at alegauss.com/urdido/docs) so it reads as one coherent guide. Applies the shared docs-writing skill (Diátaxis, templates, style guide, reader's checklist) with urdido's paths, glossary, house style and gates. Use when a feature ships with a docs update (step 3 of urdido-roadmap-docs), when a docs page is written, restructured or reviewed, or when a docs-style lint failure needs fixing. Trigger words: docs page, documentação, site/docs, docs-style, Diátaxis, guide, reference page, COVERAGE.md.
---

# Writing an urdido docs page

**Apply `docs-writing` first.** The shared skill (`~/.claude/skills/docs-writing`) has the
method, the page templates and the style guide; this file has only what is specific to
urdido, and wins where the two differ. Copied from Shio's `shio-docs-write`, the worked
example of `docs-setup`; a gap here is fixed here and in `docs-setup`.

Where a feature is documented, and whether it needs a page at all, is decided first by
`urdido-roadmap-docs`. Whether a page matches the code is `urdido-docs-sync`. This skill is
how the page is written.

## Where the pages are

- Pages: `site/docs/src/content/docs/`, `.md`, or `.mdx` when a page uses components.
  `COVERAGE.md` sits beside them and is not a page (`content.config.ts` excludes it).
- Four sections, by the reader's job (Diátaxis): `getting-started/` (the tutorial and the
  install), `guides/` (how-to), `concepts/` (explanation), `reference/`. The landing page
  is `index.mdx`, a card per page.
- Navigation: the `sidebar` in `site/docs/astro.config.mjs`. A new page needs a sidebar
  row and a card on `index.mdx`, or it builds as an unlisted route nobody reaches
  (`docs-links.test.mjs` fails on a page missing from the sidebar).
- `reference/declaration.md` is **generated**: `urdido check --reference` writes
  `docs/specs/declaration.md` from the schema and `scripts/sync-reference.mjs` copies it in.
  Never write it by hand; change the schema's text in `src/urdido/declaration.py`.

## Framework components (Starlight)

- Steps: a numbered `##` heading per step (`## 1. Install urdido`), or `<Steps>` around an
  ordered list in `.mdx`; callouts: `:::note`, `:::tip`, `:::caution`, `:::danger`; tabs:
  `<Tabs><TabItem label>`; cards: `<CardGrid><LinkCard>`.
- Components need `.mdx` and an import from `@astrojs/starlight/components`. Renaming
  `.md` to `.mdx` keeps the route.

## Product name and links

- The product is **urdido**, lowercase, even at the start of a sentence or heading. No
  lint holds it; keep it by hand.
- Internal links are root-absolute `/urdido/docs/<slug>/#anchor`, never
  `https://alegauss.com/urdido/docs` and never `./page.md` (Starlight does not resolve it).
  A link to the product page is `/urdido/#<section>`.
- Public code links point at `github.com/alegauss/urdido`.

## Glossary

| Term | Means | Avoid |
|---|---|---|
| declaration | The `video.toml` and the side files it names | config file, configuration, manifest |
| source kind | `explainer`, `scenes`, `illustrated`, `chaptered` | source type, template |
| take | One bought narration audio file, for one line of the script | voice-over file, clip (for audio) |
| line | One entry of the script, read as one take | sentence (a line holds several) |
| shot | What plays under a take: a source id and its start | clip (for a placement) |
| footage | The video files shots are cut from | assets |
| scene | A recorded film of the product, a terminal or a page | screencast |
| cut | One rendered output: the long one, a chapter, a teaser, a Short | render, export |
| Short | A vertical cut of 60 seconds or less | reel |
| plan | The timeline a build writes before it renders (`--plan`) | dry run |
| check | A refusal or measure urdido runs | validation, lint (for the user's video) |
| variant | A video built over a published base (`[video] base`) | fork, copy |
| extra | An optional install (`urdido[cards]`) | plugin, add-on |

## House style that differs from `docs-writing`

- **No em dash** in published prose, as Shio's docs (held by `docs-style.test.mjs`).
- A command example names a real file of the example or a placeholder in angle brackets
  (`<video.toml>`); never a product's brand, which lives in the declaration.
- Never claim what a check does from memory: read `docs/specs/declaration.md`, the
  command's `--help` or the module before writing it.

## Coverage

Every user-facing ship records its verdict in `site/docs/src/content/docs/COVERAGE.md`
(✅ documented at an anchor, 🧩 named but not explained, 🔒 internal) in the same commit as
the page. Keep an anchor that COVERAGE or another page links to, or update the link in the
same change; `docs-links.test.mjs` resolves both.

## Gates, in order

1. `cd site && npm test`: `scripts/docs-style.test.mjs` (the mechanical style rules) and
   `scripts/docs-links.test.mjs` (every `/urdido/docs` link and `#anchor` resolves, every
   page is in the sidebar, every COVERAGE citation exists).
2. `cd site && npm run build`: the site, then the docs area; Starlight fails on an unknown
   sidebar id.
3. `python tools/gate.py`: `tests/test_quickstart.py` reads the docs pages too (no internal
   ids, every link reaches a page, the tutorial names the example's files).
4. `node .claude/skills/urdido-docs-sync/docs-sync-report.mjs`: a command or extra no page
   names.

## Debt

`BASELINE` in `site/scripts/docs-style.test.mjs` lists the pages that still break a style
rule; it is empty. A rewrite removes its page's entry in the same commit, and the lint
fails on an entry that is paid. The 🧩 rows of `COVERAGE.md` are the pages still owed.
