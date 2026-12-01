// UR107: a docs page judged as writing, after Shio's shio-site/scripts/docs-style.test.mjs.
//
// This lint holds the half of the shared `docs-writing` style guide that a machine can check (its
// reference/LINT-RULES.md); the judgement half lives in the `urdido-docs-write` skill. It reads
// every page under site/docs/src/content/docs except COVERAGE.md (not a page) and the generated
// declaration reference (written by `urdido check --reference`, styled by the schema).
//
// The debt is a named list, BASELINE below, not a ceiling. The test fails when a page breaks a
// rule it is not listed for, and also when a listed page no longer breaks it: the list only
// shrinks, and the entry goes in the same change as the rewrite that paid it.
//
// Tuning is a list edit at the top of this file. A false positive is fixed by adding to
// PROPER_NOUNS or narrowing a phrase, never by adding a page to the baseline.

import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const CONTENT = join(dirname(fileURLToPath(import.meta.url)), "..", "docs", "src", "content", "docs");

/** Pages a person never writes: copied in by site/docs/scripts/sync-reference.mjs. */
const GENERATED = new Set(["reference/declaration.md"]);

/** Words that keep their capital inside a sentence-case heading. Acronyms and mixedCase pass on their own. */
const PROPER_NOUNS = new Set([
  "Python", "ElevenLabs", "YouTube", "Shorts", "Short", "Docker", "Node.js", "Node", "Claude", "Code",
  "Playwright", "Chromium", "Edge", "DaVinci", "Resolve", "Starlight", "Astro", "GitHub", "Windows",
  "macOS", "Linux", "Studio", "OAuth", "JSON", "TOML", "I",
]);

/**
 * Phrases that only make sense against a release the reader may never have seen. "no longer" is
 * not here: it describes a state the product reports ("a sentence the page no longer prints").
 */
const RELEASE_RELATIVE = [
  /(?<!as it )\bis now\b/i, /\bare now\b/i, /\bnow supports?\b/i, /\bas before\b/i,
  /\banymore\b/i, /\bhas been changed\b/i, /\bwas replaced\b/i,
];

/** Internal task ids: urdido's roadkeep prefix, and the two it inherited or files into. */
const INTERNAL_ID = /\b(?:UR|VM|PW)\d+\b/;

/** How the code is tested or guarded is the engineer's business, not the reader's. */
const IMPLEMENTATION_CLAIMS = [/\basserted by a test\b/i, /\ba test (asserts|fails|proves|pins)\b/i];

/** The glossary's "avoid" column (urdido-docs-write): a second name makes the reader think there are two things. */
const GLOSSARY_AVOID = [
  [/\bconfig(uration)? files?\b/i, "declaration"],
  [/\breels?\b/i, "Short"],
  [/\bvoice-?over files?\b/i, "take"],
  [/\bsource types?\b/i, "source kind"],
];

const PUBLIC_DOCS = "https://alegauss.com/urdido/docs";

/** House style, as Shio's: the docs do not use the em dash. */
const EM_DASH = /—/;

/** Today's offenders, page -> rules. Shrinks only; each rewrite removes its page's entry in the same commit. */
const BASELINE = {};

// ---------------------------------------------------------------------------------------------

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

/** github-slugger's rule, the one docs-links.test.mjs uses for Astro's heading ids. */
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

/**
 * Splits a page into its frontmatter and line-preserving views: `fences` lists every fenced block's
 * opening line and info string; `prose` is the body with frontmatter, fenced code, HTML comments
 * and inline code blanked, so a line number in it is the line in the file.
 */
function parse(text) {
  const lines = text.split(/\r?\n/);
  const front = {};
  let start = 0;
  if (lines[0] === "---") {
    const end = lines.indexOf("---", 1);
    for (const line of lines.slice(1, end)) {
      const m = line.match(/^(\w+):\s*(.*)$/);
      if (m) front[m[1]] = m[2].replace(/^["']|["']$/g, "").trim();
    }
    start = end + 1;
  }
  const prose = lines.map((line, i) => (i < start ? "" : line));
  const fences = [];
  let open = null;
  for (let i = start; i < lines.length; i++) {
    const m = lines[i].match(/^\s*(`{3,}|~{3,})\s*(\S*)/);
    if (open) {
      if (m && m[1][0] === open[0] && m[1].length >= open.length && !m[2]) open = null;
      prose[i] = "";
    } else if (m) {
      open = m[1];
      fences.push({ line: i + 1, info: m[2] });
      prose[i] = "";
    }
  }
  const body = prose.join("\n").replace(/<!--[\s\S]*?-->/g, (c) => c.replace(/[^\n]/g, " "));
  const raw = body.split("\n");
  return {
    front,
    // A heading's anchor is made from its text with the inline code in it, as Astro makes it.
    raw,
    prose: raw.map((line) => line.replace(/`[^`]*`/g, (c) => " ".repeat(c.length))),
    fences,
  };
}

function isSentenceCase(heading) {
  const words = heading
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/<[^>]+>/g, "")
    .replace(/\*\*[^*]+\*\*/g, "")
    .replace(/[*_"()]/g, "")
    .split(/\s+/)
    .filter(Boolean);
  let sentenceStart = true;
  for (const word of words) {
    const bare = word.replace(/[^\p{L}\p{N}.'-]/gu, "").replace(/[.:,;!?]+$/, "");
    const first = sentenceStart || /^\d+\.$/.test(word);
    sentenceStart = /[:.?!]$/.test(word);
    if (first || !bare || !/^\p{Lu}/u.test(bare)) continue;
    if (PROPER_NOUNS.has(bare) || /^\p{Lu}[\p{Lu}\p{N}]+s?$/u.test(bare) || /\p{Ll}\p{Lu}/u.test(bare)) continue;
    return false;
  }
  return true;
}

/** Every rule, run over one page: `{ rule: [ "line: detail", ... ] }`. */
function check(text) {
  const { front, raw, prose, fences } = parse(text);
  const out = {};
  const hit = (rule, line, detail) => (out[rule] ??= []).push(`${line}: ${detail}`);

  if (!front.title) hit("frontmatter-title", 1, "no title");
  const description = front.description ?? "";
  if (description.length < 70 || description.length > 160) {
    hit("frontmatter-description", 1, `description is ${description.length} characters; aim for 70 to 160`);
  }
  for (const { line, info } of fences) if (!info) hit("fence-language", line, "fence names no language");

  let previous = 1;
  const slugs = new Set();
  prose.forEach((line, i) => {
    const n = i + 1;
    const heading = line.match(/^(#{2,6})\s+(.+?)\s*#*\s*$/);
    if (heading) {
      const level = heading[1].length;
      if (level > previous + 1) hit("heading-levels", n, `h${level} after h${previous}`);
      previous = level;
      const text = raw[i].replace(/^#{2,6}\s+/, "").replace(/\s*#*\s*$/, "");
      const slug = slugify(text);
      if (slugs.has(slug)) hit("heading-unique", n, `"${text}" repeats an anchor on this page`);
      slugs.add(slug);
      if (!isSentenceCase(heading[2])) hit("heading-sentence-case", n, `"${heading[2]}"`);
    }
    for (const re of RELEASE_RELATIVE) if (re.test(line)) hit("release-relative", n, line.match(re)[0]);
    if (INTERNAL_ID.test(line)) hit("internal-ids", n, line.match(INTERNAL_ID)[0]);
    for (const re of IMPLEMENTATION_CLAIMS) if (re.test(line)) hit("implementation-claims", n, line.match(re)[0]);
    const unlabelled = line.replace(/\*\*[^*]+\*\*/g, "");
    for (const [re, use] of GLOSSARY_AVOID) {
      if (re.test(unlabelled)) hit("glossary", n, `"${unlabelled.match(re)[0]}": say "${use}"`);
    }
    if (/\[(click )?here\]\(/i.test(line)) hit("click-here", n, "link text says where it goes");
    if (line.includes(`](${PUBLIC_DOCS}`)) hit("absolute-self-link", n, "link the page as /urdido/docs/...");
    if (EM_DASH.test(line)) hit("em-dash", n, "house style: no em dash");
  });
  return out;
}

const MATRIX = join(CONTENT, "COVERAGE.md");
const results = walk(CONTENT)
  .filter((path) => /\.mdx?$/.test(path) && path !== MATRIX)
  .map((file) => ({ file, page: relative(CONTENT, file).split(sep).join("/") }))
  .filter(({ page }) => !GENERATED.has(page))
  .map(({ file, page }) => ({ page, found: check(readFileSync(file, "utf8")) }))
  .sort((a, b) => a.page.localeCompare(b.page));

test("docs-style: the lint reads every page and prints its debt", () => {
  assert.ok(results.length >= 12, `only ${results.length} pages under ${CONTENT}`);
  const perRule = {};
  for (const { found } of results) {
    for (const [rule, hits] of Object.entries(found)) {
      (perRule[rule] ??= { pages: 0, hits: 0 }).pages++;
      perRule[rule].hits += hits.length;
    }
  }
  const owed = Object.values(BASELINE).reduce((sum, rules) => sum + rules.length, 0);
  console.log(`docs-style: ${results.length} pages, baseline ${Object.keys(BASELINE).length} pages / ${owed} page-rules`);
  for (const [rule, { pages, hits }] of Object.entries(perRule).sort()) {
    console.log(`  ${rule.padEnd(24)} ${String(pages).padStart(3)} pages ${String(hits).padStart(5)} hits`);
  }
});

test("docs-style: no page breaks a style rule it is not listed for", () => {
  const regressions = [];
  for (const { page, found } of results) {
    const allowed = new Set(BASELINE[page] ?? []);
    for (const [rule, hits] of Object.entries(found)) {
      if (allowed.has(rule)) continue;
      for (const hit of hits.slice(0, 5)) regressions.push(`  ${page}:${hit}  [${rule}]`);
      if (hits.length > 5) regressions.push(`  ${page}: ... ${hits.length - 5} more [${rule}]`);
    }
  }
  assert.equal(
    regressions.length,
    0,
    "a docs page breaks the style guide (docs-writing reference/STYLE.md; the project skill is "
      + "urdido-docs-write). Fix the page; a false positive is fixed in the lists at the top of "
      + `site/scripts/docs-style.test.mjs, never by adding the page to BASELINE.\n${regressions.join("\n")}`,
  );
});

test("docs-style: the baseline names no debt that has been paid", () => {
  const stale = [];
  const byPage = new Map(results.map((r) => [r.page, r.found]));
  for (const [page, rules] of Object.entries(BASELINE)) {
    const found = byPage.get(page);
    if (!found) {
      stale.push(`  ${page}: no such page`);
      continue;
    }
    for (const rule of rules) if (!found[rule]) stale.push(`  ${page}: ${rule}`);
  }
  assert.equal(
    stale.length,
    0,
    "these baseline entries are paid. Remove them from BASELINE in "
      + `site/scripts/docs-style.test.mjs, in this change, so the list only shrinks:\n${stale.join("\n")}`,
  );
});
