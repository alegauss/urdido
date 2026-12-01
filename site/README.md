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
npm run build      # tsc, client, SSR, then the prerender: the page, og.png, the touch icon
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
| `src/routes.ts` | The routes and their metadata, read by the prerender |
| `src/components/Chrome.tsx` | The design system's nav and footer, with urdido's brand |
| `src/components/` | The page's own sections |
| `public/icon.svg` | The mark: warp threads with a play triangle across them |
| `public/favicon.svg` | The mark at tab size, without the threads |
| `scripts/prerender.mjs` | The prerender, `og.png` and `apple-touch-icon.png` |

Media is never versioned here either: a video the page shows is fetched from where it is
published, never committed under `public/`.
