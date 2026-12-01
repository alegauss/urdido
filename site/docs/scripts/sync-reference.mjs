// UR106: the declaration reference is generated, never written here. `urdido check --reference`
// writes docs/specs/declaration.md from the schema, and tests/test_declaration.py holds that file
// current; this copies it into the docs area as a page on every build, with Starlight's
// frontmatter in place of its H1. The copy is gitignored, so there is one source.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const docsDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const source = join(docsDir, "..", "..", "docs", "specs", "declaration.md");
const target = join(docsDir, "src", "content", "docs", "reference", "declaration.md");

const text = readFileSync(source, "utf8");
const heading = /^# .*\r?\n/;
if (!heading.test(text)) throw new Error(`${source} no longer opens on its H1; update sync-reference.mjs`);

const page = [
  "---",
  "title: The declaration",
  "description: Every table and key a video.toml takes, generated from urdido's schema.",
  "---",
  "",
  text.replace(heading, "").trimStart(),
].join("\n");

mkdirSync(dirname(target), { recursive: true });
writeFileSync(target, page);
console.log("sync-reference: docs/specs/declaration.md -> src/content/docs/reference/declaration.md");
