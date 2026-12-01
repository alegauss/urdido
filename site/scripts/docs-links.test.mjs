// UR107: every link inside /urdido/docs reaches a page, and every #anchor a heading on it, after
// Shio's shio-site/scripts/docs-links.test.mjs.
//
// Astro rewrites the links it generates and not the ones typed in a page, so every hand-typed link
// is root-absolute (`/urdido/docs/<slug>/#anchor`). A link nobody checks is a 404 nobody sees until
// a reader clicks, so this reads the sources, needs no build, and runs in the site's own suite. The
// generated declaration page is read from its source, docs/specs/declaration.md.

import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const SITE = join(dirname(fileURLToPath(import.meta.url)), "..");
const CONTENT = join(SITE, "docs", "src", "content", "docs");
const DECLARATION = join(SITE, "..", "docs", "specs", "declaration.md");
const DOCS = "/urdido/docs/";
/** The site's own routes outside the docs a page may link to by root path. */
const SITE_ROUTES = ["/urdido/#", "/urdido/privacy/"];

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

/** github-slugger's rule, which Astro uses for heading ids: lowercase, punctuation out, spaces to -. */
function slugify(heading) {
  return heading
    .replace(/`([^`]*)`/g, "$1")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[*_]/g, "")
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s-]/gu, "")
    .replace(/\s/g, "-");
}

/** Prose only: a link inside fenced code is an example, not a link. */
const prose = (text) => text.split(/^```[\s\S]*?^```\s*$/m).join("\n");

function anchorsOf(text) {
  const anchors = new Set();
  const seen = new Map();
  for (const [, heading] of prose(text).matchAll(/^#{2,6}\s+(.+?)\s*$/gm)) {
    const base = slugify(heading);
    const count = seen.get(base) ?? 0;
    anchors.add(count ? `${base}-${count}` : base);
    seen.set(base, count + 1);
  }
  return anchors;
}

const MATRIX = join(CONTENT, "COVERAGE.md");
const pages = new Map();
for (const file of walk(CONTENT).filter((path) => /\.mdx?$/.test(path) && path !== MATRIX)) {
  const slug = relative(CONTENT, file).split(sep).join("/").replace(/\.mdx?$/, "").replace(/(^|\/)index$/, "");
  const text = readFileSync(file, "utf8");
  pages.set(slug, { text, anchors: anchorsOf(text) });
}
// The generated page, from its one source, whether or not a build has copied it in.
pages.set("reference/declaration", { text: "", anchors: anchorsOf(readFileSync(DECLARATION, "utf8")) });

test("docs-links: the documentation has its landing page and every section's pages", () => {
  for (const slug of ["", "getting-started/first-video", "guides/declare-and-build", "concepts/checks", "reference/cli"]) {
    assert.ok(pages.has(slug), `the ${slug || "landing"} page is missing`);
  }
});

test("docs-links: every page is in the sidebar", () => {
  const config = readFileSync(join(SITE, "docs", "astro.config.mjs"), "utf8");
  const missing = [...pages.keys()].filter((slug) => slug && !config.includes(`"${slug}"`));
  assert.deepEqual(missing, [], "a page missing from the sidebar in site/docs/astro.config.mjs builds as a route nobody reaches");
});

test("docs-links: every link inside /urdido/docs reaches a page, and its anchor a heading on it", () => {
  const broken = [];
  for (const [slug, { text }] of pages) {
    const links = [
      ...prose(text).matchAll(/\]\((\/urdido\/[^)\s]*)\)/g),
      ...text.matchAll(/(?:href|link)[=:]\s*"?(\/urdido\/[^"\s]*)"?/g),
    ].map(([, href]) => href);
    for (const href of links) {
      if (SITE_ROUTES.some((route) => href.startsWith(route)) || href === "/urdido/") continue;
      if (!href.startsWith(DOCS)) {
        broken.push(`${slug || "index"}: ${href} (not a docs page nor a site route)`);
        continue;
      }
      const [path, hash] = href.split("#");
      if (/\.\w+$/.test(path)) {
        if (!existsSync(join(SITE, "docs", "public", path.slice(DOCS.length)))) {
          broken.push(`${slug || "index"}: ${href} (no such file under site/docs/public)`);
        }
        continue;
      }
      const target = path.slice(DOCS.length).replace(/\/$/, "");
      const page = pages.get(target);
      if (!page) broken.push(`${slug || "index"}: ${href} (no such page)`);
      else if (hash && !page.anchors.has(hash)) broken.push(`${slug || "index"}: ${href} (no #${hash} there)`);
    }
    for (const [, href] of prose(text).matchAll(/\]\((\.{1,2}\/[^)\s]+\.mdx?(?:#[^)\s]*)?)\)/g)) {
      broken.push(`${slug || "index"}: ${href} (a file link Starlight does not resolve; link /urdido/docs/<slug>/)`);
    }
  }
  assert.deepEqual(broken, [], `${broken.length} broken link(s) in the documentation`);
});

test("docs-links: every page and #anchor COVERAGE.md cites exists", () => {
  // The matrix's verdicts are page + anchor; its links stay file-relative (`./guides/publish.md#…`)
  // so they also read on GitHub, which is why they are resolved here rather than rewritten.
  const text = readFileSync(MATRIX, "utf8");
  const broken = [];
  for (const [, target, hash] of text.matchAll(/\]\(\.\/([^)\s#]+?)\.mdx?(?:#([^)\s]*))?\)/g)) {
    const page = pages.get(target.replace(/(^|\/)index$/, ""));
    if (!page) broken.push(`${target} (no such page)`);
    else if (hash && !page.anchors.has(hash)) broken.push(`${target}#${hash} (no such anchor)`);
  }
  assert.ok(text.includes("](./"), "COVERAGE.md cites no page, so this check read nothing");
  assert.deepEqual([...new Set(broken)], [], `${broken.length} broken citation(s) in COVERAGE.md`);
});
