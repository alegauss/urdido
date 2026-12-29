# Documentation coverage

Not a page: `content.config.ts` leaves it out of the collection. It maps every shipped
feature cluster to the end-user page and anchor that documents it, so a feature with no row
is a visible gap rather than a forgotten one. `urdido-roadmap-docs` says when a row changes;
`site/scripts/docs-links.test.mjs` fails on a citation that reaches no page or anchor.

Verdicts: ✅ documented at the anchor · 🧩 named, not yet explained (a task to write it) ·
🔒 deliberately internal, no public page.

## Declare, check and build

| Cluster | Verdict | Where |
|---|---|---|
| The declaration, its tables and keys | ✅ | [The declaration](./reference/declaration.md) |
| The side files' keys, the cards' colours and words | ✅ | [The declaration](./reference/declaration.md#the-side-files) |
| `urdido check`, unknown keys, languages, stale cuts | ✅ | [Declare and build](./guides/declare-and-build.md#2-check-it) |
| The plan and the build, every cut | ✅ | [Declare and build](./guides/declare-and-build.md#5-build) |
| Card lengths and a length budget (`[cards] seconds`, `title`, `closing`, `[video] max_seconds`) | ✅ | [Declare and build](./guides/declare-and-build.md#fit-a-cut-to-a-length) |
| Variants of a published video | ✅ | [Declare and build](./guides/declare-and-build.md#a-variant-of-a-published-video) |
| Series from one template (`urdido expand`) | ✅ | [Declare and build](./guides/declare-and-build.md#a-series-of-one-structure) |
| Storyboard edits by beat id (`urdido storyboard`) | 🧩 | [Commands](./reference/cli.md#build-and-check) |
| A DaVinci Resolve project (`--project`, `urdido export`) | 🧩 | [Extras and tools](./reference/extras.md#programs) |

## Source kinds

| Cluster | Verdict | Where |
|---|---|---|
| explainer: shots, `"auto"` starts, moments, `find` pins, callouts, credits, the takes it reads | ✅ | [Source kinds](./concepts/source-kinds.md#explainer) |
| scenes | ✅ | [Source kinds](./concepts/source-kinds.md#scenes) |
| A scene's vertical cut following its `focus` marks | ✅ | [Source kinds](./concepts/source-kinds.md#scenes) |
| illustrated | ✅ | [Source kinds](./concepts/source-kinds.md#illustrated) |
| chaptered, one recording per language, its checked `chapters.json`, the starter example | ✅ | [Source kinds](./concepts/source-kinds.md#chaptered) |
| An explainer's mix: the shared mixer, `[music]` and `[audio]` | ✅ | [Source kinds](./concepts/source-kinds.md#explainer) |
| rendered, a picture drawn elsewhere over a timeline, its footage sound and effects | ✅ | [Source kinds](./concepts/source-kinds.md#rendered) |
| The bed under footage that sounds (`[music] footage`) | ✅ | [Source kinds](./concepts/source-kinds.md#the-bed-under-footage-that-sounds) |
| A rendered cut at its declared frame, vertical included (`[video] frame`) | ✅ | [Source kinds](./concepts/source-kinds.md#rendered) |
| The picture over many spans: pieces, progress, a stalled ffmpeg stopped (`URDIDO_STALL_SECONDS`) | ✅ | [Source kinds](./concepts/source-kinds.md#a-long-picture-over-many-spans) |
| A silent chaptered or rendered video (`[video] silent`) | ✅ | [Source kinds](./concepts/source-kinds.md#a-silent-video) |
| A drawn presenter | ✅ | [Source kinds](./concepts/source-kinds.md#a-drawn-host-on-screen) |
| A kind of your own (entry point) | ✅ | [Source kinds](./concepts/source-kinds.md#a-kind-of-your-own) |

## Narration

| Cluster | Verdict | Where |
|---|---|---|
| Plan and buy takes (`urdido prepare`) | ✅ | [Narrate a video](./guides/narration.md#1-plan-the-takes) |
| One prepare at a time, a stale lock taken over | ✅ | [Narrate a video](./guides/narration.md#one-run-at-a-time) |
| Takes heard back, pronounce, lexicon, retakes, word times | ✅ | [Narrate a video](./guides/narration.md#3-hear-them-back) |
| Prosody, approved voices, a cloned voice's `reference` recording, long and misplaced pauses, cut last words and level closes, the `prosody` extra's 16 kHz track | ✅ | [Narrate a video](./guides/narration.md#4-hold-how-it-sounds) |
| How exact a reading must be (`exactness`) | ✅ | [Narrate a video](./guides/narration.md#how-exact-the-reading-must-be) |
| The log of takes bought again (`urdido takes`) | ✅ | [Narrate a video](./guides/narration.md#see-why-takes-were-bought-again) |
| A voice review page (`urdido voice`) | ✅ | [Narrate a video](./guides/narration.md#5-review-the-voice-on-one-page) |
| What was heard in a refused name's place, over every take | ✅ | [Narrate a video](./guides/narration.md#when-a-name-is-not-heard) |
| Spellings of a name tried before one is declared (`urdido spell`) | ✅ | [Narrate a video](./guides/narration.md#try-spellings-before-you-choose-one) |
| The best of several takes (`best_of`, `<line>.takes.json`) | ✅ | [Narrate a video](./guides/narration.md#the-best-of-several-takes) |
| Buying stops when three takes in a row lose the same name | ✅ | [Narrate a video](./guides/narration.md#the-best-of-several-takes) |
| A refused take replaced by one already on disk after a `lexicon` change | ✅ | [Narrate a video](./guides/narration.md#the-best-of-several-takes) |
| A free voice on this machine (`--service`, no `prices`), its credit line and `[narration] commercial` | ✅ | [Narrate a video](./guides/narration.md#a-voice-on-this-machine) |
| A voice's seed and instruction (`seed`, `direct`, `question`, `seeds.json`) | ✅ | [Narrate a video](./guides/narration.md#seed-and-instruction) |
| A script's own line names (`lines`), a voice-only declaration with no `[source]` | ✅ | [Narrate a video](./guides/narration.md#name-your-own-lines) |
| Two voices, delivery, directions | ✅ | [Narrate a video](./guides/narration.md#two-voices) |
| Respelling for the voice (`pronounce`, a line's `say`) | ✅ | [Narrate a video](./guides/narration.md#respell-what-the-voice-reads) |
| A take given by file, never bought (`given`) | ✅ | [Narrate a video](./guides/narration.md#a-take-you-did-not-buy) |
| A line bought sentence by sentence (`by_sentence`, `breath`, `--retake <line>.s<k>`) | ✅ | [Narrate a video](./guides/narration.md#sentence-by-sentence) |
| Spoken claims and their evidence (`urdido claims`) | 🧩 | [What urdido checks](./concepts/checks.md#before-anything-is-built) |

## Footage and scenes

| Cluster | Verdict | Where |
|---|---|---|
| Declared record steps (`urdido record`), a step's program found on `PATH` | ✅ | [Record scenes](./guides/record-scenes.md#run-the-declared-steps) |
| Product instances (`urdido instance`) | ✅ | [Record scenes](./guides/record-scenes.md#start-a-clean-product-instance) |
| Terminal sessions | ✅ | [Record scenes](./guides/record-scenes.md#film-a-terminal-session) |
| Product recordings paced to the narration (`recording/moves`, `recording/clock`) | ✅ | [Record scenes](./guides/record-scenes.md#pace-a-product-recording-to-its-narration) |
| Quoted pages (`urdido page`) | ✅ | [Record scenes](./guides/record-scenes.md#film-a-quoted-page) |
| Footage index, shot descriptions and closing card (`urdido footage`, `--describe`, `--end`) | ✅ | [Record scenes](./guides/record-scenes.md#index-a-footage-clip) |
| Footage candidates and rights (`urdido library`), an explainer's library shots | ✅ | [Source kinds](./concepts/source-kinds.md#shots-from-the-media-library) |

## Publish and measure

| Cluster | Verdict | Where |
|---|---|---|
| Thumbnail and title | ✅ | [Publish a video](./guides/publish.md#the-thumbnail-and-its-title) |
| Shorts, their crop or full-width fit, their pointer, their fonts folder, their file names, and text the crop would cut | ✅ | [Publish a video](./guides/publish.md#the-shorts) |
| End screen | ✅ | [Publish a video](./guides/publish.md#the-end-screen) |
| YouTube upload | ✅ | [Publish a video](./guides/publish.md#upload) |
| An outside MP4 uploaded with its files (`--file`) | ✅ | [Publish a video](./guides/publish.md#a-cut-urdido-did-not-build) |
| Scheduling, sync, retitle and retire of an uploaded video | ✅ | [Publish a video](./guides/publish.md#once-it-is-up) |
| Retention and funnel | ✅ | [Publish a video](./guides/publish.md#read-the-curve) |
| Published transcript (`urdido publish`) | 🧩 | [Commands](./reference/cli.md#publish-and-measure) |

## Checks, install and the library

| Cluster | Verdict | Where |
|---|---|---|
| What is refused and measured | ✅ | [What urdido checks](./concepts/checks.md) |
| A pointing sentence needs pinned footage, refused by check and build, not by prepare | ✅ | [What urdido checks](./concepts/checks.md#before-anything-is-built) |
| A narrated cut refused with a take missing | ✅ | [What urdido checks](./concepts/checks.md#while-and-after-it-builds) |
| Flash and true-peak refusals, their remedies, `[qa] flashes = "warn"` | ✅ | [What urdido checks](./concepts/checks.md#while-and-after-it-builds) |
| Finished-cut checks on an outside MP4 (`urdido review`) | ✅ | [What urdido checks](./concepts/checks.md#a-cut-rendered-elsewhere) |
| The polyweave primitive each step uses | ✅ | [What urdido checks](./concepts/checks.md#which-checks-run-through-polyweave) |
| Install, extras and programs | ✅ | [Install urdido](./getting-started/install.md), [Extras and tools](./reference/extras.md) |
| The Python API | ✅ | [From Python](./reference/python.md) |
| The Claude Code skill | ✅ | [Install urdido](./getting-started/install.md#use-it-from-a-coding-agent) |
| The module reference, the gates, the release tooling, roadkeep | 🔒 | Internal: `docs/video-maker.md`, `CLAUDE.md` |
