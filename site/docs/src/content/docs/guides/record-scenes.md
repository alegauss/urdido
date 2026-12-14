---
title: Record scenes
description: Film the product, a terminal session or a quoted web page for real, from steps the declaration names, so nothing on screen is staged.
sidebar:
  order: 3
---

Nothing on screen in an urdido video is staged. A scene is the product working on a
clean instance, a terminal is a real session run and replayed, and a quoted page is the
page as it is served. This guide records each of them from the declaration.

## Run the declared steps

`[[record.step]]` entries declare the commands that record a video's scenes:

```sh
urdido record video.toml
```

It runs them in order, stops at the first failure, and leaves the last complete
recording untouched. A step's program is found on `PATH` as a shell would find it, so
`npx` runs `npx.cmd` on Windows, and a program found nowhere stops the run by name. `--list` shows the steps and what a failed run left, and
`--from <step>` resumes a failed run at that step.

## Start a clean product instance

```sh
urdido instance fresh video.toml <name>
```

A recording runs against a product instance the declaration names: a Compose fixture,
or one `docker run` written exactly as a person types it, so a scene that shows the
start shows the command that really ran. The actions are `plan`, `up`, `fresh`, `reset`,
`down` and `status`. It needs Docker, and stops by name when Docker is missing.

## Film a terminal session

Declare what to type under `[terminal.scenes.<scene>] commands`. Then:

1. `urdido terminal video.toml` runs each command for real in a cleared folder and keeps
   what it printed. `[terminal] keep` trims a long output to the lines worth reading.
2. `npx urdido-film-terminal terminal/session.json footage/terminal`, from the
   `@alegauss/urdido-record` npm package, types each command and shows its output in the
   terminal replay's window. Install it in the project with
   `npm install --save-dev @alegauss/urdido-record playwright`.

Declare both as `[[record.step]]` entries and `urdido record` makes them in order. A
command that fails refuses the session, and the shot under a line is
`terminal:<scene>`.

`examples/urdido-short` in the repository declares a whole short this way: a terminal
that checks and builds the first example, narrated by a voice on your machine. Its
`video.toml` lists the commands that record, voice and build it.

## Pace a product recording to its narration

A product scene is your own Playwright script against the clean instance. Two modules of
`@alegauss/urdido-record` give it the moves and the timing every recording shares:

- `recording/moves`: `storyMoves(page, { record, mark })` draws a visible pointer, moves
  it to a control before a click, types at a hand's pace and scrolls slowly
  (`glide`, `scrollBy`). With `record: false` the same steps run as a test, at once.
- `recording/clock`: `storyClock(page, { record, takeLength })` runs each `chapter`,
  starts a line where `speak` is called and returns when its take ends, so the action
  waits for it with `until`. `focus` and `release` mark what the frame follows,
  `skipping` marks a wait the video cuts, and `write` saves `chapters.json`.

Pass the clock's `mark` to the moves, and every element clicked or typed into is kept as
a focus mark. `takeLength(narration, language, name)` reads a take's length, and gives 0
for a take that no longer speaks its line.

## Film a quoted page

Declare the page under `[page.scenes.<name>]`, with its `url` and the sentences to `find`:

```toml
[page.scenes.post]
url = "https://example.org/the-post"
find = ["The first sentence quoted.", "The second one."]
hold = 2.5
```

`urdido page video.toml` (or `--scene post` for one) opens the published page in a
browser and films it with each sentence found and highlighted, into
`footage/page/<name>.webm`; the shot is `page:<name>`. A sentence the page no longer
prints stops the film, so a quote that drifted from its source is never filmed.

## Index a footage clip

```sh
urdido footage footage/src/clip.mp4
```

It measures the clip's shot cuts, black and still stretches in one pass and keeps them
beside it as `clip.mp4.index.json`, keyed by the file's hash. A shot whose start is
`"auto"` reads that index, so a clip is measured again only when it changes. Commit the
index with the declaration, as you commit a take's `.prov.json`: the clip stays out of
git, and the index (with what `--describe` saw, which a model run produced) is kept.

```sh
urdido footage footage/src/clip.mp4 --describe
```

`--describe` also asks the local vision model polyweave runs (its `[vision]` model, never
a paid service) what the middle frame of each shot shows and which words are on it, and
keeps the answers in the index. A shot that names what it wants (`"at": { "find": ... }`)
asks the same on its first plan, so the flag only shows you the descriptions ahead of
time.

### The closing card

A store trailer ends on a card: the logo, the price, the store badges. The index records
where that card starts (`end`) and how it was found. urdido cuts before it only when it
can trust the answer:

| Found by | How | Used |
|---|---|---|
| `eye` | You confirmed it, below | Yes |
| `described` | The vision model describes the last shots as a logo, title or store card | Yes |
| `still` | A still picture holds from inside the last 25 seconds to the end | Yes |
| `scene` | The last cut or black frame 25 to 4 seconds from the end | No: shown as a hint |

A trusted card is never played: an `"auto"` start, an explainer shot's footage and a clip
looped under a card all stop before it. `urdido footage <clip>` prints what it found.
Confirm it, or say the clip has none:

```sh
urdido footage footage/src/clip.mp4 --end 68.9
urdido footage footage/src/clip.mp4 --end none
```

A confirmed answer is kept until the file changes.
