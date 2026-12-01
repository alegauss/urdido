import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { siteThemeScript } from "@viglet/viglet-design-system/site";

// GitHub Pages serves a project site under the repository's name, so the site lives at
// https://alegauss.com/urdido/ and every asset path carries the prefix. Written here and in
// src/content.ts, and nowhere else.
export const BASE = "/urdido/";

// The key the theme choice is stored under; src/content.ts names the same one for the toggle.
const THEME_KEY = "urdido-theme";

// The pre-paint theme script comes from the design system rather than being typed into
// index.html, so the page and the toggle cannot disagree about the rule. Replace-or-throw: a
// template that lost its anchor would ship a flash of the wrong theme.
function themeScript(): Plugin {
  const anchor = "<!--theme-script-->";
  return {
    name: "theme-script",
    transformIndexHtml(html) {
      if (!html.includes(anchor)) throw new Error(`index.html lost its ${anchor} anchor`);
      return html.replace(anchor, () => `<script>${siteThemeScript(THEME_KEY)}</script>`);
    },
  };
}

// UR104: the version PyPI serves, read once at build time rather than typed, so the first release
// is what the next build shows. Before it, or offline, the page installs from the source instead.
async function publishedVersion(): Promise<string | null> {
  try {
    const answer = await fetch("https://pypi.org/pypi/urdido/json", { headers: { "User-Agent": "urdido-site" } });
    if (!answer.ok) throw new Error(`PyPI answered ${answer.status}`);
    const project = (await answer.json()) as { info: { version: string } };
    return project.info.version;
  } catch (error) {
    console.warn(`site: no urdido release read from PyPI (${(error as Error).message}); the page installs from the source`);
    return null;
  }
}

export default defineConfig(async () => ({
  base: BASE,
  plugins: [react(), tailwindcss(), themeScript()],
  define: { __VERSION__: JSON.stringify(await publishedVersion()) },
  build: { outDir: "dist", emptyOutDir: true },
}));
