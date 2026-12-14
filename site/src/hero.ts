// UR100: what the hero shows beside the short, read from the short's own declaration in
// examples/urdido-short at build time, never retyped here, so the page cannot show a file the
// video was not built from.
import declaration from "../../examples/urdido-short/video.toml?raw";
import script from "../../examples/urdido-short/script.json";
import shots from "../../examples/urdido-short/shots.json";

// The release asset the short was uploaded as: media is never versioned, so the cut and its
// poster live on the repository's site-media release and the captions beside the page.
const MEDIA = "https://github.com/alegauss/urdido/releases/download/site-media";
export const short = {
  video: `${MEDIA}/urdido-short.en.mp4`,
  poster: `${MEDIA}/urdido-short.en.poster.jpg`,
  // Measured from the build's plan (video/parts/urdido-short.en.plan.json), seconds.
  seconds: 18.2,
};

// The tables that say what the video is; the terminal's commands and the record steps that
// film it are left to the file itself.
const SHOWN = new Set(["video", "source", "source.closing.en", "narration"]);

/** The declaration's video tables, without comments, as the file holds them. */
export function declared(text: string = declaration): string {
  const kept: string[] = [];
  let showing = false;
  for (const line of text.split(/\r?\n/)) {
    const table = /^\[([^\]]+)\]\s*$/.exec(line);
    if (table) {
      showing = SHOWN.has(table[1]);
      if (showing && kept.length) kept.push("");
    }
    if (showing && line.trim() && !line.trimStart().startsWith("#")) kept.push(line);
  }
  return kept.join("\n");
}

/** The lines the short says, from its script, in the order its shots play them. */
export const said: string[] = shots.segments.map(
  (segment) => (script as unknown as Record<string, { en?: string }>)[segment.take]?.en ?? "",
);

/** How many languages the declaration names. */
export function languages(text: string = declaration): number {
  const line = /^languages\s*=\s*\{([^}]*)\}/m.exec(text);
  return line ? line[1].split(",").filter((pair) => pair.includes("=")).length : 0;
}

export const facts = { seconds: short.seconds, takes: shots.segments.length, languages: languages() };
