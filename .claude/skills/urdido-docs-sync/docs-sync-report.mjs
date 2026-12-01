// UR107: the reverse report, code -> docs, after Shio's shio-docs-sync/docs-sync-report.mjs.
//
// The docs gates (site/scripts/docs-*.test.mjs) read the pages; nothing reads the product to ask
// what it has that no page names. This does, for the populations urdido can enumerate:
//
//   - the commands `urdido --help` lists, named on no page as `urdido <command>`;
//   - the extras pyproject.toml declares (but `test`), named on no page;
//   - COVERAGE.md rows marked 🧩 (named, not yet explained), as a reminder.
//
// Usage, from the repository root:  node .claude/skills/urdido-docs-sync/docs-sync-report.mjs [--json] [--strict]
// --strict exits 1 on any gap; the default is 0, because a gap can be deliberate.

import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const ROOT = process.cwd();
const CONTENT = join(ROOT, "site", "docs", "src", "content", "docs");
const args = new Set(process.argv.slice(2));

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path) : [path];
  });
}

const pages = walk(CONTENT)
  .filter((p) => /\.mdx?$/.test(p) && !p.endsWith("COVERAGE.md"))
  .map((p) => readFileSync(p, "utf8"))
  .join("\n");

const help = execFileSync("python", ["-m", "urdido", "--help"], { cwd: ROOT, encoding: "utf8" });
const commands = [...help.matchAll(/^ {4}(\w[\w-]*)\s{2,}\S/gm)].map(([, name]) => name);

const pyproject = readFileSync(join(ROOT, "pyproject.toml"), "utf8");
const extrasBlock = pyproject.split("[project.optional-dependencies]")[1]?.split(/^\[/m)[0] ?? "";
const extras = [...extrasBlock.matchAll(/^(\w[\w-]*)\s*=/gm)].map(([, name]) => name).filter((n) => n !== "test");

const coverage = readFileSync(join(CONTENT, "COVERAGE.md"), "utf8");
const partial = coverage.split("\n").filter((l) => l.includes("| 🧩 |")).map((l) => l.split("|")[1].trim());

const report = {
  commands: { declared: commands.length, unnamed: commands.filter((c) => !pages.includes(`urdido ${c}`)) },
  extras: { declared: extras.length, unnamed: extras.filter((e) => !pages.includes(`\`${e}\``)) },
  partial,
};

if (args.has("--json")) console.log(JSON.stringify(report, null, 2));
else {
  console.log(`commands: ${report.commands.declared} declared, named on no page: ${report.commands.unnamed.join(", ") || "none"}`);
  console.log(`extras:   ${report.extras.declared} declared, named on no page: ${report.extras.unnamed.join(", ") || "none"}`);
  console.log(`COVERAGE 🧩 (named, not explained): ${partial.length}`);
  for (const row of partial) console.log(`  - ${row}`);
}
const gaps = report.commands.unnamed.length + report.extras.unnamed.length;
process.exit(args.has("--strict") && gaps ? 1 : 0);
