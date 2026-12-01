// Every word on the page, in English only, as modelado's site is: there is no i18n layer and
// no second language route. What is not a word (the base, the links) is written once here too.

export const THEME_KEY = "urdido-theme";
export const BASE = "/urdido/";
export const repoUrl = "https://github.com/alegauss/urdido";
export const docsUrl = (page: string) => `${repoUrl}/blob/main/docs/${page}`;
export const quickstartUrl = docsUrl("quickstart.md");

/** A file under public/, with the base. */
export const asset = (path: string) => `${BASE}${path}`;

export const words = {
  meta: {
    title: "urdido: your product video, rebuilt with every release",
    description:
      "urdido builds a narrated product video from one text file: the cuts, the voice-over, the captions, the cards and the Shorts. Change a line and rebuild, and the video matches the product again.",
  },
  nav: {
    // With the base, so they lead home from any other route too.
    links: [
      { href: `${BASE}#problem`, label: "Why" },
      { href: quickstartUrl, label: "Docs" },
      { href: repoUrl, label: "Source" },
    ],
    cta: "Get started",
    themeLabel: (next: string) => `Switch to the ${next} theme`,
  },
  intro: {
    eyebrow: "urdido · narrated video from a text file",
    title: "Your product video, rebuilt with every release.",
    lead:
      "urdido turns one declaration (what is said, what plays under it, in which languages) into a finished video: the cuts, the voice-over mix, the title cards, the captions and the vertical Shorts. When the product changes, you change a line and run a build, and the video matches the product again. No editing project to reopen, no editor to wait for.",
    start: "Get started",
    source: "See the source",
  },
  // UR101: the buyer's problem before any feature. Each row is a cost a product team already
  // pays, and what changes for the team with urdido; never which module does it.
  pain: {
    eyebrow: "The problem",
    title: "Product videos age faster than the product.",
    lead: "Every release moves a screen, renames a button or changes a flow. The video recorded for the last one goes on telling customers something that is no longer true, and re-cutting it waits for whoever has an afternoon and the editing project.",
    before: "Today",
    after: "With urdido",
    rows: [
      {
        pain: "The demo still shows last release's screens.",
        answer: "The video is a text file in your repository. A change is a line edited and a build run, not an editor's afternoon.",
      },
      {
        pain: "A second language doubles the editing.",
        answer: "Every language is the same declaration with its own voice-over. The cuts, the cards and the captions follow each take's timing.",
      },
      {
        pain: "Nobody can review an edit before it ships.",
        answer: "The declaration is reviewed like code, in a pull request: what is said, what plays under it, and where each clip came from.",
      },
      {
        pain: "Only the person who made it can change it.",
        answer: "There is no editor's project to hand over. Anyone on the team can read the declaration, check it and build it.",
      },
    ],
  },
  footer: {
    links: [
      { href: quickstartUrl, label: "Quickstart" },
      { href: docsUrl("specs/declaration.md"), label: "Declaration reference" },
      { href: repoUrl, label: "GitHub" },
      { href: "https://alegauss.com/", label: "alegauss.com" },
    ],
    disclaimer: "urdido is open source.",
  },
} as const;
