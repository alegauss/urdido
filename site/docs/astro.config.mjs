// UR106: urdido's end-user documentation, at https://alegauss.com/urdido/docs/.
//
// It used to be loose Markdown in the repository's docs/, read on GitHub between the roadmap's
// ledgers. It is an Astro + Starlight area inside the site now, the shape Shio's shio-site/docs
// runs. Two joins to the site next door, and both are load-bearing:
//
// - BASE. Astro rewrites the links it generates and NOT the ones typed in a page, so every
//   hand-typed link is root-absolute and already carries `/urdido/docs/`. Change the base here
//   and those change with it, or every typed link 404s in production alone.
// - OUT_DIR. The site builds to `site/dist/` and this area into a subdirectory of it, which is
//   the one directory the Pages deploy uploads. Astro empties outDir before writing and `vite
//   build` empties `dist/`, which is why the site's build runs this one LAST.
import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";

const BASE = "/urdido/docs";
const OUT_DIR = "../dist/docs";

export default defineConfig({
  site: "https://alegauss.com",
  base: BASE,
  outDir: OUT_DIR,
  trailingSlash: "always",
  integrations: [
    starlight({
      title: "urdido",
      description: "The documentation of urdido, which builds a narrated video from one declaration.",
      logo: { src: "./src/assets/urdido-mark.svg", alt: "urdido" },
      favicon: "/favicon.svg",
      social: [{ icon: "github", label: "GitHub", href: "https://github.com/alegauss/urdido" }],
      // The site's look: its warm palette on Starlight's tokens, its brand, nav and footer.
      customCss: ["./src/styles/docs.css"],
      components: {
        Head: "./src/components/Head.astro",
        SiteTitle: "./src/components/SiteTitle.astro",
        SocialIcons: "./src/components/SocialIcons.astro",
        Footer: "./src/components/Footer.astro",
      },
      editLink: { baseUrl: "https://github.com/alegauss/urdido/edit/main/site/docs/" },
      lastUpdated: false,
      // By the reader's job (Diataxis): learn it once, do a task, understand it, look a key up.
      sidebar: [
        { label: "Start here", items: ["getting-started/first-video", "getting-started/install"] },
        {
          label: "Guides",
          items: ["guides/declare-and-build", "guides/narration", "guides/record-scenes", "guides/publish"],
        },
        { label: "Concepts", items: ["concepts/source-kinds", "concepts/checks"] },
        {
          label: "Reference",
          items: ["reference/declaration", "reference/cli", "reference/extras", "reference/python"],
        },
      ],
    }),
  ],
});
