// Every word on the page, in English only, as modelado's site is: there is no i18n layer and
// no second language route. What is not a word (the base, the links) is written once here too.

export const THEME_KEY = "urdido-theme";
export const BASE = "/urdido/";
export const repoUrl = "https://github.com/alegauss/urdido";
// UR106: the documentation is the Starlight area at /urdido/docs/ (site/docs), one page per slug.
export const docsUrl = (slug = "") => `${BASE}docs/${slug ? `${slug}/` : ""}`;
export const quickstartUrl = docsUrl("getting-started/first-video");
export const skillUrl = `${repoUrl}/blob/main/skills/urdido/SKILL.md`;
// UR104: every "Get started" lands on the page's last section, the two ways in.
export const startUrl = `${BASE}#start`;
// UR100: the short's declaration, to build it yourself.
export const shortUrl = `${repoUrl}/tree/main/examples/urdido-short`;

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
      { href: `${BASE}#how`, label: "How it works" },
      { href: `${BASE}#trust`, label: "Trust" },
      { href: docsUrl(), label: "Docs" },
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
    // UR100: the short urdido built about itself, beside the file it was built from.
    showcase: {
      file: "video.toml",
      says: "script.json says",
      becomes: "becomes",
      video: "The video urdido built from it",
      label: "An 18-second short urdido built about itself, playing muted with captions",
      facts: (seconds: number, takes: number, languages: number) => [
        { value: `${Math.round(seconds)} s`, label: "long" },
        { value: String(takes), label: takes === 1 ? "voiced line" : "voiced lines" },
        { value: String(languages), label: languages === 1 ? "language" : "languages" },
      ],
      source: "Build it yourself: examples/urdido-short",
    },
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
  // UR102: how a video gets made, for someone who will not open a terminal.
  journey: {
    eyebrow: "How it works",
    title: "Five steps from a text file to a published video",
    steps: [
      {
        title: "Declare",
        body: "Write what is said, what plays under each line and in which languages, in a video.toml your team keeps beside the product.",
      },
      {
        title: "Check",
        body: "Every mistake is named before anything renders or is paid for: a misspelled key with the right one, a missing language, a cut older than its inputs.",
      },
      {
        title: "Narrate",
        body: "Buy the voice-over takes, then hear them back. A product name said wrong refuses the take, with the second it happened.",
      },
      {
        title: "Build",
        body: "One command makes the video, its captions, the vertical Shorts and the thumbnail, then measures loudness and flashes on the finished file.",
      },
      {
        title: "Publish",
        body: "The description and its chapters are written from the declaration, and the upload lists what it will send before it sends anything.",
      },
    ],
  },
  // UR102: the source kinds (UR98 added rendered), told as the videos a product team asks for.
  kinds: {
    eyebrow: "What you can make",
    title: "The videos a product team keeps asking for",
    more: "How to build it",
    items: [
      {
        kind: "explainer",
        title: "A feature, explained",
        body: "Narration over footage of the product or of licensed clips, with each keyword called out on screen when the voice says it.",
      },
      {
        kind: "scenes",
        title: "The release tour",
        body: "Your product filmed scene by scene on a clean instance, each line of narration over its own scene, recorded again when the product changes.",
      },
      {
        kind: "illustrated",
        title: "An editorial piece",
        body: "Drawn cards and declared media, every clip with its licence, held to the most checks before anything renders.",
      },
      {
        kind: "chaptered",
        title: "A course from one recording",
        body: "One recording cut into chapters, with an opening, title cards and push-ins on what matters, plus a teaser and vertical clips.",
      },
      {
        kind: "rendered",
        title: "A picture drawn elsewhere",
        body: "A page, Remotion or Blender draws the picture; urdido places the narration, mixes and masters it, writes the captions and chapters, and checks the cut.",
      },
    ],
  },
  // UR103: why the video can be trusted. Each item is a check the docs' concepts/checks page describes,
  // phrased as the mistake it keeps from going out; no claim the code does not keep.
  trust: {
    eyebrow: "Why you can trust it",
    title: "The mistakes are caught before anyone watches",
    lead: "Whoever publishes a product video answers for it. urdido refuses what it can catch before it spends time or money, and measures what it made before it calls the video done.",
    items: [
      {
        title: "A line that points at nothing",
        body: "When the narrator says “look”, a shot must be pinned to that word, or the explainer is refused.",
      },
      {
        title: "A product name said wrong",
        body: "Each voice-over take is heard back against its line. A name the script must get right refuses the take, with the second it was said.",
      },
      {
        title: "A video older than the product",
        body: "A cut whose takes, scenes or declaration changed since it was built is named before it goes out, so you build it again.",
      },
      {
        title: "A language left half done",
        body: "Every card, line and chapter title must exist in every declared language, so no cut ships with another language's words.",
      },
      {
        title: "Text that does not fit",
        body: "Broken characters, a glyph the font lacks and text that overflows its box are refused before rendering.",
      },
      {
        title: "Too loud, or a flash",
        body: "Loudness, peaks and one-frame flashes are measured on the finished file; a refusal names the second and the clip.",
      },
    ],
    staged: {
      title: "Nothing on screen is staged.",
      body: "A scene is the product working on a clean instance. A terminal is a real session, run and replayed, never typed by hand. A clip carries its licence and its credit. What the video shows is what the product does.",
    },
    more: "Everything urdido checks",
  },
  // UR104: the page ends on a first build, with one path for whoever drives urdido and one
  // for the manager who hands it over.
  start: {
    eyebrow: "Get started",
    title: "Your first video this afternoon",
    lead: "The quickstart builds a short example video with nothing bought or recorded: the media is generated, so you see the whole build before writing a video of your own.",
    build: {
      title: "If you will build it",
      body: "You need Python 3.12 or newer and ffmpeg on your PATH.",
      released: (version: string) => [
        `pip install urdido   # ${version}`,
        "git clone https://github.com/alegauss/urdido",
        "cd urdido",
        "python examples/first-video/make_media.py",
        "urdido build examples/first-video/video.toml --language en",
      ],
      fromSource: [
        "git clone https://github.com/alegauss/urdido",
        "cd urdido",
        "pip install -e .",
        "python examples/first-video/make_media.py",
        "urdido build examples/first-video/video.toml --language en",
      ],
      copy: "Copy",
      copied: "Copied",
      guide: "Read the quickstart",
      reference: "The declaration reference",
    },
    handOver: {
      title: "If you will hand it to your team",
      body: "urdido ships a Claude Code skill that writes the declaration, checks it and builds it. A teammate asks for the video in plain words; the skill follows the order of work and fixes what the checks refuse.",
      skill: "See the skill",
      source: "Browse the source",
    },
  },
  // UR105: what the site and the package send, store and never collect. The services named are
  // the ones the package's code calls: ElevenLabs (src/urdido/prepare.py, providers/scribe.py)
  // and the YouTube Data API (src/urdido/upload.py).
  policy: {
    path: "/privacy/",
    title: "urdido privacy policy",
    description: "What urdido and its website send, store and never collect: the package has no telemetry, and the site counts visits only if you allow it.",
    eyebrow: "Privacy policy",
    heading: "What urdido sends, stores and never collects",
    updated: "Last updated 1 December 2026.",
    sections: [
      {
        title: "In short",
        body: [
          "urdido is a program you run on your own computer. It has no account, no telemetry, no analytics and no crash reporting, and sends nothing to its developer. Your declarations, footage, takes and videos stay where you keep them.",
        ],
      },
      {
        title: "What the package connects to",
        body: [
          "ElevenLabs (api.elevenlabs.io), only when you buy narration or have a take heard back. Buying sends the lines of your script with your own key, and nothing is paid without the flags that authorise it. Hearing a take back, or writing its word times, sends that take's audio for transcription. What ElevenLabs does with it is set by its own terms and privacy policy.",
          "YouTube, through Google's Data API (googleapis.com), only when you run urdido upload with --execute. It sends the cut, its thumbnail, captions and description to your own channel, through an OAuth sign-in kept in a folder you choose outside the repository.",
          "Nothing else. Building, checking, cutting Shorts and drawing thumbnails run on your computer.",
        ],
      },
      {
        title: "This website",
        body: [
          "This site counts visits with Google Analytics only if you allow it in the banner. Nothing is loaded from Google before you choose, and Analytics settings in the footer changes the choice. The choice is shared with the other sites under alegauss.com. GitHub Pages, which serves the site, records requests as any web server does.",
        ],
      },
      {
        title: "Children",
        body: ["urdido collects no personal information from anyone, children included."],
      },
      {
        title: "Changes and contact",
        body: [
          "A change to this policy is published on this page with its date. Questions go to the project's issues on GitHub.",
        ],
      },
    ],
    contact: "Open an issue on GitHub",
    contactUrl: `${repoUrl}/issues`,
  },
  footer: {
    links: [
      { href: quickstartUrl, label: "Quickstart" },
      { href: docsUrl("reference/declaration"), label: "Declaration reference" },
      { href: `${BASE}privacy/`, label: "Privacy" },
      { href: repoUrl, label: "GitHub" },
      { href: "https://alegauss.com/", label: "alegauss.com" },
    ],
    disclaimer: "urdido is open source.",
  },
} as const;
