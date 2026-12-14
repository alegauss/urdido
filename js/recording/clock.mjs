// A recording's chapters, timed against the narration it will carry (UR15): where each chapter
// starts and ends in the recording, where its best moment is, where its line is spoken, what the
// frame should follow and which waits a viewer should not sit through. It writes chapters.json,
// which a video cuts the recording by. It was copied into each recording that had chapters.
//
//   const clock = storyClock(page, { record, takeLength, step: test.step });
//   const moves = await storyMoves(page, { record, mark: clock.mark });
//   await clock.chapter("1. Arrives", async () => {
//     const line = clock.speak("chapter-1");    // the line starts here; returns when it ends
//     await clock.type(box, "a tent", line);     // typed over what is left of the line
//     await clock.until(line);
//   });
//   clock.write("recordings/story", { language: "en" });
//
// Not recording, nothing waits and nothing is measured: the same chapters run as a test.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { seconds } from "./seconds.mjs";

/**
 * How long a take runs, or 0 when it is missing or no longer speaks its line, so the action
 * does not wait for a line the video will not carry.
 *
 * @param {Object} narration A narration (narration/takes' `takes()`): `takeFile`, `lines`, `current`.
 * @param {string} language  The take's language, e.g. "en" or "pt-BR".
 * @param {string} name      The line, e.g. "chapter-1".
 * @return {number} Its length in seconds.
 */
export function takeLength(narration, language, name) {
  const file = narration.takeFile(language, name);
  const text = Object.fromEntries(narration.lines())[name]?.[language];
  return narration.current(file, text) ? seconds(file) : 0;
}

/**
 * The chapters of one recording.
 *
 * @param {import('playwright').Page} page               The visit.
 * @param {Object}                    options
 * @param {boolean}                   options.record     Pace the action and keep the marks.
 * @param {function(string): number}  options.takeLength A line's length in seconds (0 for none).
 * @param {Function}                  options.step       Runs a chapter by its title, e.g.
 *                                                       Playwright's `test.step`; by default it
 *                                                       just runs it.
 * @param {function(): number}        options.clock      Milliseconds now; Date.now by default.
 */
export function storyClock(page, {
  record = true, takeLength: length = () => 0, step = (_, run) => run(), clock = Date.now,
} = {}) {
  const started = clock();
  const now = () => (clock() - started) / 1000;
  const chapters = [];
  let highlighted = null;
  let voiced = null;
  let told = null;
  let focused = [];
  let skipped = [];

  const wait = (s) => (record && s > 0 ? page.waitForTimeout(s * 1000) : undefined);
  const lineEnd = (name) => {
    const s = record ? length(name) : 0;
    return now() + (s ? s + 0.4 : 0);
  };

  /** Hold on what is on screen, for a viewer to read it. */
  const linger = async (s = 3.5) => wait(s);
  /** The chapter's best moment, held on: the still and the short are taken at it. */
  const highlight = async () => {
    await linger(5);
    highlighted = now() - 2.5;
  };
  /** Wait until a moment (a line's end), if it is still ahead. */
  const until = async (deadline) => wait((deadline ?? 0) - now());
  /** A chapter's line starts here; returns when it ends. */
  const speak = (name) => {
    const end = lineEnd(name);
    voiced = { name, at: now() };
    return end;
  };
  /** The line about the result, spoken over the action instead of over the result held still. */
  const tell = (name) => {
    const end = lineEnd(name);
    told = { name, at: now() };
    return end;
  };
  /** A box for the frame to push in on, as the step starts. */
  const mark = (box) => {
    if (record) focused.push({ at: now(), box });
  };
  /** The element a step acts on, for the frame to push in on. */
  const focus = async (locator) => {
    if (!record) return;
    const box = await locator.boundingBox().catch(() => null);
    if (box) mark(box);
  };
  /** Back to the full frame, for a step whose result is the whole page. */
  const release = () => {
    if (record) focused.push({ at: now() });
  };
  /** A wait a viewer should not sit through, kept as `skip` for the video to cut. */
  const skipping = async (waited) => {
    const from = now();
    await waited();
    skipped.push({ from, to: now() });
  };
  /**
   * Typed over what is left of a line, a little ahead of its end: never slower than a person
   * reads, never faster than one types. Not recording, the field is filled at once.
   */
  const type = async (field, text, deadline = null) => {
    if (!record) return field.fill(text);
    await field.fill("");
    const left = deadline ? (deadline - now() - 0.8) * 1000 : 0;
    const delay = deadline ? Math.min(220, Math.max(40, left / Math.max(1, text.length))) : 55;
    await field.pressSequentially(text, { delay });
    return until(deadline);
  };
  /** One chapter: its body runs, and where it started and ended goes to chapters.json. */
  const chapter = async (title, body) => step(title, async () => {
    const start = now();
    highlighted = null;
    voiced = null;
    told = null;
    focused = [];
    skipped = [];
    await body();
    if (highlighted === null) await highlight();
    chapters.push({
      title,
      start,
      highlight: highlighted,
      ...(voiced ? { voice: voiced } : {}),
      ...(focused.length ? { focus: focused } : {}),
      ...(skipped.length ? { skip: skipped } : {}),
      ...(told ? { result: told } : {}),
      end: now(),
    });
  });
  /**
   * chapters.json in `out`: `{ record, ...fields, chapters }`, the language among the fields.
   *
   * @param {string} out    The recording's folder.
   * @param {Object} fields What the video reads beside the chapters, e.g. { language: "en" }.
   * @return {string} The file written.
   */
  const write = (out, fields = {}) => {
    mkdirSync(out, { recursive: true });
    const file = join(out, "chapters.json");
    writeFileSync(file, JSON.stringify({ record, ...fields, chapters }, null, 2));
    return file;
  };

  return { now, chapters, chapter, speak, tell, until, linger, highlight, mark, focus, release, skipping, type, write };
}
