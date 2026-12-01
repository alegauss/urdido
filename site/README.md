# urdido site

The public site, in English, at `https://alegauss.com/urdido/`: a self-contained Vite + React 19
+ TypeScript + Tailwind v4 workspace, after modelado's. The Python package, its gates and its
release neither build nor need it.

It is written for the person who decides whether a team adopts urdido, usually a product
manager: the promise, a video urdido built, the cost it removes, how a video gets made, why it
can be trusted, and the first build.

The chrome is the family's: the nav, footer, buttons and theme toggle come from
`@viglet/viglet-design-system/site`, the colours from its warm tone (the `--vg-*` tokens), and the
prerender and social card from its `/vite` helpers. The page between the nav and the footer is
urdido's own.

## Commands

```
npm install        # once
npm run dev        # dev server at /urdido/
npm --prefix docs install   # once, for the docs area
npm run build      # tsc, client, SSR, the prerender (the page, og.png, the touch icon), then the docs area
npm --prefix docs run dev   # the docs area alone, at /urdido/docs/
npm run preview    # serve the built dist/
```

`npm run build` is the gate, run by `.github/workflows/site.yml` on every pull request that touches
`site/`; a push to main deploys the same build to GitHub Pages. The prerender writes the page's
title, description, canonical and og:url by replace-or-throw, so a template that lost an anchor
fails the build.

## Where things live

| Path | What |
|---|---|
| `src/content.ts` | **Every word**, and the base and the links, written once. English only |
| `src/routes.ts` | The routes (the page and `/privacy/`), their metadata and the SoftwareApplication JSON-LD, read by the prerender |
| `src/components/Chrome.tsx` | The design system's nav and footer, with urdido's brand |
| `src/components/Sections.tsx`, `Start.tsx` | The page's own sections: the pain, the five steps, the kinds, the checks, the first build |
| `src/components/Consent.tsx` | Google Analytics only after the visitor allows it, sharing the `alegauss-consent` key and property with the alegauss.com hub and modelado: one answer holds for all |
| `src/components/Policy.tsx` | The privacy policy at `/privacy/`. Its words are in `content.ts` and name only the services the package's code calls (ElevenLabs, the YouTube Data API): change them when that changes |
| `vite.config.ts` `__VERSION__` | The version PyPI serves, read at build time: `pip install urdido` once released, the install from the source until then |
| `public/llms.txt` | urdido summarised for language models, with its links |
| `docs/` | The end-user documentation at `/urdido/docs/`: its own Astro Starlight package, built last into `dist/docs` because each earlier step empties `dist/`. Pages are in `docs/src/content/docs/` by Diataxis (getting started, guides, concepts, reference); the sidebar in `docs/astro.config.mjs` lists each one. Hand-typed links are root-absolute (`/urdido/docs/<slug>/`), since Astro rewrites only the links it generates |
| `scripts/docs-style.test.mjs`, `scripts/docs-links.test.mjs` | `npm test`, the docs gates (after Shio's): the mechanical style rules with a shrinking `BASELINE`, and every `/urdido/docs` link, anchor, sidebar row and `COVERAGE.md` citation. The skills `urdido-docs-write`, `urdido-roadmap-docs` and `urdido-docs-sync` (in `.claude/skills/`) say how a page is written, when it changes and how it is checked |
| `docs/src/content/docs/COVERAGE.md` | Not a page: every shipped feature cluster mapped to its page and anchor (✅), a page that only names it (🧩), or internal (🔒) |
| `docs/scripts/sync-reference.mjs` | Copies `docs/specs/declaration.md` (written by `urdido check --reference`, held current by `tests/test_declaration.py`) into the area as `reference/declaration`, gitignored: one source |
| `public/icon.svg` | The mark: warp threads with a play triangle across them |
| `public/favicon.svg` | The mark at tab size, without the threads |
| `scripts/prerender.mjs` | The prerender, `og.png` and `apple-touch-icon.png` |

Media is never versioned here either: a video the page shows is fetched from where it is
published, never committed under `public/`.
