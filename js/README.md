# @alegauss/urdido-record

The Node.js recording and narration helpers of [urdido](https://alegauss.com/urdido/),
which builds a narrated video from one declaration (`video.toml`). The Python package
(`pip install urdido`) checks, voices and assembles the video. This package films the
scenes that go into it.

```
npm install --save-dev @alegauss/urdido-record playwright
npx playwright install chromium
```

It needs Node.js 20 or later. Playwright comes from your project, as does ffmpeg on the
PATH for filming. The version always matches the urdido release it was published with.

## Film a terminal session

`urdido terminal video.toml` runs the commands a declaration lists under
`[terminal.scenes.<scene>]` and keeps what they printed in `terminal/session.json`.
This command films each scene from that record, typing the commands key by key:

```
npx urdido-film-terminal terminal/session.json footage/terminal --title bash
```

It writes one `footage/terminal/<scene>.webm` per scene. `--scene NAME` films one.

## The modules

| Import | What it does |
|---|---|
| `@alegauss/urdido-record/film-terminal` | `filmSession(sessionFile, out, { title, scene })`, the command above as a function. |
| `@alegauss/urdido-record/terminal-replay` | `sessionLines(jsonl)` reads a Claude Code session's `stream-json` record; `filmTerminal(browser, { lines, title, out })` replays those lines as a terminal scene. |
| `@alegauss/urdido-record/recording/moves` | `storyMoves(page, { record, mark })` gives a Playwright page a visible pointer, hand-paced `click` and `type`, and slow `glide` and `scrollBy` scrolls; with `record: false` the same steps run as a test. `layoutAt(page, width)` lays pages out at a phone's width. Also importable as `@alegauss/urdido-record/story-moves`. |
| `@alegauss/urdido-record/recording/clock` | `storyClock(page, { record, takeLength })` times a recording's chapters against its narration (`chapter`, `speak`, `tell`, `until`, `focus`, `release`, `skipping`, `highlight`) and writes the `chapters.json` a video is cut by. |
| `@alegauss/urdido-record/narration/takes` | Reads a `script.json`, gives the text a voice speaks, and says whether each take is current. |
| `@alegauss/urdido-record/narration/opening` | `checkOpening({ narration })` refuses an intro that opens with a preamble ("today I want to…", "subscribe"), or that reaches its declared proof too late, before a take is bought. |
| `@alegauss/urdido-record/narration/buy` | `buy(...)` buys the takes through polyweave's `voice.lines` within the budget in the project's `polyweave.toml`, skipping every take that is still current. |
| `@alegauss/urdido-record/recording/seconds` | `seconds(file)` gives a media file's length in seconds, via ffprobe. |

```js
import { storyMoves } from "@alegauss/urdido-record/recording/moves";
import { storyClock, takeLength } from "@alegauss/urdido-record/recording/clock";

const clock = storyClock(page, { record, takeLength: (name) => takeLength(narration, "en", name) });
const moves = await storyMoves(page, { record, mark: clock.mark }); // before the first navigation
await clock.chapter("1. Searches", async () => {
  const line = clock.speak("chapter-1"); // the line starts here, and this is when it ends
  await moves.click(page.getByRole("button", { name: "Search" }));
  await clock.until(line);
  await moves.glide(page.getByText("Results"));
});
clock.write("recordings/story", { language: "en" });
```

## Documentation

- [Record scenes](https://alegauss.com/urdido/docs/guides/record-scenes/)
- [The urdido docs](https://alegauss.com/urdido/docs/)
- [A whole short made this way](https://github.com/alegauss/urdido/tree/main/examples/urdido-short)

Apache-2.0.
