# Improvements

## Block A — Package foundation (urdido installable from PyPI)

### §UR19 Releases through trusted publishing

Copy polyweave's `publish.yml` and `tools/release.py`. A `v*` tag builds the sdist and
wheel, runs `twine check --strict`, refuses a tag that differs from `__version__`,
publishes to TestPyPI and then PyPI through trusted publishing (no token, environments
`testpypi` and `pypi`), and opens a GitHub release with notes from the changelog.
`tools/release.py patch|minor|major` bumps, commits and tags on a clean `main`.

The wheel must carry the package data the build needs at run time: `export/finish.lua`,
card templates, and the JavaScript helpers if they ship inside it (Block B decides).

**Done when** `0.1.0` installs from PyPI into a fresh virtualenv and `urdido build
--help` answers.

## Block B — The engine extracted (videomaker without marketing)

### §UR30 The JavaScript side packaged

`prepare.py:30-38` runs `node` on `narration/takes.mjs` and `opening.mjs` found at
`Path(__file__).parents[1]`, which a wheel does not have. `takes.mjs` duplicates
`narration.py`; `buy.mjs` buys through polyweave; `story-moves.mjs`,
`terminal-replay.mjs` and `recording/seconds.mjs` are recording helpers using only Node
built-ins.

Port the opening gate to Python so the build needs no node. Publish the recording and
narration helpers as one npm package (`urdido-record`, or a scope), versioned with the
Python one, so consumers import it by name. The narration currency rules then exist
once, in Python, with the JS reading the result.

**Done when** `urdido prepare` runs without node, and marketing's scripts can import the
helpers from the npm package.

### §UR34 Where polyweave ends and urdido begins

polyweave PW712 (preflight and repetition), PW713 (interval preview), PW714 (media
catalogue), PW715 (build progress) and PW716 (claims) were filed from marketing; each
names a videomaker module as the temporary adapter, and each assumes polyweave owns an
authored cut, beats and narration anchors. That is urdido.

Agree the boundary: polyweave keeps the media primitives (stock, capture, voice and word
times, HTML to still, measuring a finished file, frames and contact sheets, provenance,
budgets); urdido keeps the declaration, timeline, cuts, cards, mix, checks over a cut,
review and publishing. Then move or narrow those PW lines, leaving polyweave the
primitive each one needs, and file urdido's remaining side here.

**Done when** no open PW line plans composition, and each urdido check names the
polyweave primitive it uses.

### §UR43 The lint baseline the import left

Where it happened: UR21 merged marketing's `video-maker/` history into `src/urdido/` and
`tests/`. That code was written without ruff, and on arrival `ruff check` reported about
2,100 findings (1,916 of them E501 at 88 columns, then I001, B023, F811, B905, UP035,
F401) and `ruff format --check` wanted to rewrite 87 files.

What was done: reformatting would have buried every module's history under one commit,
which is what the history import exists to keep. So `pyproject.toml` carries a generated
baseline: `[tool.ruff.lint.per-file-ignores]` lists each imported file with exactly the
codes it broke, and `[tool.ruff.format] exclude` lists the 87 unformatted files. New
files are held to the full rules.

What to do: pay the list down module by module, preferably with the change that next
touches the module, so blame moves with real work. Safe fixes (`ruff check --fix` for
I001, F401, UP035, UP037, UP017) can go in one pass. B023 (a closure over a loop
variable) and B905 (`zip` without `strict`) are possible bugs and need reading, not
suppressing. A file leaves both lists once it is clean, and nothing is ever added.

**Done when** both lists in `pyproject.toml` are gone and `ruff check` and `ruff format
--check` pass on the whole tree.

### Â§UR47 The side files and values checked

UR23 gave video.toml a key schema (`urdido.declaration.SCHEMA`). UR56 typed its values
(NUMBER, TEXT, FLAG, LIST), and the steps since check every side file the declaration
names against its own shape with the same did-you-mean refusal: the narration script,
the storyboard, the cards, the highlights, the claims and the translation tables
(`side_files`, `check_side_files`, run by `urdido check` and by `Project` before any
work).

What is left: the defaults still live at each `.get(key, default)` in the modules, so
the reference and the JSON Schema cannot say what an absent key means. Give each table a
dataclass holding its types and its defaults, load the declaration into them once in
`Project`, and let `reference()` and `json_schema()` read the dataclasses rather than
the key table.

Done when no module reads a default that the model does not hold, and
docs/specs/declaration.md names each key's default.

## Block C — Adoption in marketing (video-maker replaced by urdido)

### §UR41 Every video rebuilt and compared

Rebuild every declared video with urdido and compare with the last video-maker build:
turing/wordpress (story and developer, both languages), shio/promo (long cut and
shorts), japode/wordpress, japode/primeiro-bug. Compare plans, captions, descriptions,
credits and QA (duration, streams, loudness); the frames come from the review sheets.
Expect one full rebuild per video unless the cache keys survive the install.

Differences are either explained by a deliberate change in the extraction or fixed.
japode/docker and japode/scion stay on their copied scripts until UR4.

**Done when** each video's comparison is recorded with no unexplained difference.

### §UR42 The in-repo framework removed

Delete `video-maker/` from marketing, with its `.gitignore` lines (`*.egg-info/`,
`video-maker/spikes/out/`), the untracked `.polyweave/*.py` scratch scripts that import
it, and the remaining mentions in marketing's README and in visibility's `CLAUDE.md`.
Marketing's remaining Block B (channel analytics, VM28 and VM32) stays there under a new
title.

**Done when** marketing has no `video-maker/` folder, every video builds from the pinned
urdido, and `roadkeep lint` passes in both repositories.

## Block D — Inherited from video-maker (marketing Block B)

### §UR4 The explainer video on video-maker (was marketing VM34)

video-maker was grown from the recorded product demo (Viglet Turing for WordPress,
Viglet Shio), and the first video of another kind went around it. The Japode Docker and
Scion videos each carry their own build.py, narration.mjs, check-takes.py, capture and
film scripts, thumbnail.py and short.py, and the two copies already differ (the Scion
one has the brand and the new Shorts rules, the Docker one does not).

What an explainer needs from the framework, all of it already working in japode/scion:

- shots from Creative Commons footage, each a source, a start second, a duration, a speed and a box that keeps an author's own text out, panned slowly;
- the page and terminal films, declared since UR53 as `[page.scenes]` and `[terminal.scenes]`, so `film-page.py` and the terminal scripts go;
- callouts timed to the words said, with a one-line definition for a new term;
- a channel theme (japode/brand: fonts, colours, logo, thumbnail layout) as the cards theme is for the product videos;
- the description with chapters and the CC BY credits of the clips actually used;
- the Shorts, through `urdido shorts` (UR2), each video declaring `[shorts]`.

Done when the Docker and Scion videos are each a video.toml built by `python -m
videomaker build`, their copied bin/ scripts are removed, and the published cuts are
reproduced (the golden-check rule of Block B). This is also the condition for giving
video-maker a repository of its own: two owners, Viglet and Japode, using it.

### §UR15 One recording driver (was marketing VM16)

`tests/e2e/story/shopper.story.mjs` and `developer/install.developer.mjs` in the Turing
repository copy the driver (`speak`, `tell`, `until`, `focus`, `release`, `skipping`,
`highlight`, `chapter`), the developer copy without `skip` or `tell`;
`video-maker/story-moves.mjs` copies the pointer and has drifted (`__storyCursor`, no
deadline pacing). Make `video-maker/recording/`: `moves.mjs` (pointer, reach, glide with
a deadline, scrollBy, layoutAt) and `storyClock`, which writes `chapters.json`
byte-compatible. The driver also records each clicked element's box as a `focus` mark,
in `cenas.json` for a scene: Viglet Shio's 9:16 shorts (VM12) crop its scenes at the
centre today and cut the console's left edge, and would follow the box instead.

The plugin's specs reach it through `tests/e2e/marketing.mjs`, whose contract is that
"only a recording needs it; the stories run as tests without it". Keep that contract:
the driver is loaded only when recording, and without the marketing repository the specs
fall back to plain steps with no pointer or pacing. This edits Turing's specs, so it
ships with a commit there too.

**Done when** the three recordings use the one driver, a re-recording produces the same
`chapters.json` shape, and Turing's stories pass as tests with
`VIGLET_MARKETING_WORDPRESS` pointing nowhere.

### §UR75 Narration from a local voice service

Found while trying VoiceStudio 0.5.8 (github.com/debpalash/VoiceStudio), a local
text-to-speech app, as a free replacement for ElevenLabs narration (2026-11-24). The
Jogarei site's /tv/ already voices its lines with it through its own script, outside
urdido.

**What ties urdido to ElevenLabs today.**
- `urdido prepare` (`prepare.py`) accepts a service only when its `[service]` table prices the script's `model`, and refuses an authorized run without `--max-cost` and a priced unit. A free service has no price to match.
- The takes land as `{locale}/{key}.mp3`, and the payload carries ElevenLabs' delivery knobs (`stability`, `similarity`, `style`).
- `prepare` builds the transcriber from the voice's own service profile and prices it at that profile's `scribe_v1` (`narration_words.py` takes any transcriber), and `Takes.current` compares ElevenLabs' delivery settings.
- The credit line's per-language default names ElevenLabs (`publish/strings.py`); a declaration can override it, but the default is false for a VoiceStudio take.

**What urdido should do.** Once polyweave voices lines through VoiceStudio (polyweave PW729):
1. Let `prepare` choose a service that costs nothing, planned by time instead of price.
2. Declare the voice as a VoiceStudio profile plus `engine` and `seed` in `video.toml`, and accept WAV takes.
3. Take word times from a local transcriber. polyweave's `sound.speech` already times words with faster-whisper (polyweave PW703), and VoiceStudio's `/v1/audio/transcriptions` with `timestamp_granularities[]=word` does too.
4. Write the credit line from the service and engine each take records.
5. Refuse a build for a commercial channel when a take's recorded licence (polyweave PW729) is non-commercial, as OmniVoice's CC-BY-NC is.

### §UR77 Shots from a trailer URL, with an automatic window and a credit

Jogarei TV airs third-party game trailers: each program shows eight to ten Steam
trailers, read from the catalogue's store URLs. site/scripts/tv-cuts.mjs measures every
trailer and chooses the stretch that airs (283 measured on 2026-11-26), and the page
credits each clip to its game and studio.

urdido's explainer reads footage only from `<footage>/src/<id>.mp4` with a start second
`at` typed in the shots file (`pipelines/explainer.py`). A clip without a credit is
refused only when the description is written, and only where `[description]` is
declared, so `--plan` never checks it.

Half of this exists elsewhere. `urdido library` (`library.py`, the illustrated source's)
records url, title, author, licence and retrieval date per asset, refuses to approve one
without them, ties reviewed ranges to the file's hash, and fetches through polyweave
`stock.fetch`, from pixabay and pexels only.

What urdido needs:

- explainer shots that name a library asset, so the credit, licence and range checks
  apply to them, and a credit refused at `--plan`, not only at description time;
- `library fetch` from a plain URL (MP4, HLS or DASH), recorded with origin and date;
  where polyweave's fetch cannot take a URL, that is a polyweave line;
- an automatic window: skip black frames, still cards and logo intros, keep a stretch
  of the asked length, reported in `--plan` so a person can override it. It sets the
  same `at` UR84 solves from a word, so the two must agree on which wins.

### §UR83 Per-sentence takes with a delivery direction

Found on Jogarei's Radar de Ofertas pilot (JO312/JO333, 2026-11-28 and 29). The owner
heard the first cuts and said the host "parece que está lendo um texto sem empolgação",
and that the line about the next game was out of sync with the picture.

What urdido lacks:

- A take is one script block (`intro`, `chapter-N`, `chapter-N-result`, `outro`,
  `narration.py`), so four or five sentences are read and bought together, and a
  sentence cannot be retaken or paced alone.
- Delivery is global: `stability`, `similarity` and `style` are one setting for the
  whole script (`prepare.py`), and polyweave's `voice.lines` takes one per lines file.
  VoiceStudio's `--instruct` (VoxCPM2) takes a direction per line, which is what made
  the JO333 reads sound alive.

Cutting on a sentence inside a take already works: illustrated beats take `from_word`
and `[anchors]` pin a mark to a take's word. The out-of-sync cut was a hand edit, not a
missing anchor.

The JO333 workaround lives in `.cache/tv/video/piloto-ofertas/vertical/` of the Jogarei
repo: `falas.json` holds one sentence per line with its direction, and `gerar-voz.py`
reads each sentence alone.

urdido should let a script line carry a `direction`, passed to a service that takes one
(and per-line delivery settings for one that takes those instead), let a block be split
into sentence takes placed with a declared breath between them, and record both in the
take's provenance so a changed direction is a retake. Lines are grouped for
`voice.lines` the way UR80 groups them by speaker, hence that dep.

### §UR90 Best of N takes per sentence, scored, with a ledger

Found on Jogarei's Radar de Ofertas (JO333, 2026-11-29). Today a take is kept as soon as
one passes the last-word check. When it is wrong in another way, someone changes the
seed by hand and reads it again. The barro-4 sentence went through seeds 46 and 47 that
way, and the first one said "e ainda R$ 2,00" for "nem dá dois reais".

A local voice (UR75) costs GPU time, not money, so it can afford several takes. urdido
should:

- read N takes per sentence (declared, e.g. 3);
- score each with the checks that exist: the words heard (the normalised comparison), the last word whole and the closing fall (UR95's measures), the prosody profile, and the measured length;
- keep the best take.

It should also write a ledger per sentence: text, direction, seed, every take's scores
and why the kept one won. A changed sentence is read again alone. An unchanged one keeps
its take, and the ledger says so.

### §UR91 One voice review page per build

Found on Jogarei's Radar de Ofertas (JO312/JO333, 2026-11-28 and 29). To answer "is the
voice right", the agent rebuilt the state from scattered files each round: the Whisper
JSON of every take, the voice log, the sync record and frames pulled with ffmpeg. The
owner had no single place to review the voice either.

urdido should write one review page per build and language, beside the cut. For every
sentence it shows:

- the text and what was heard, the differing words marked;
- the waveform and the pitch curve;
- the take kept, its scores and the takes it beat;
- its place on the timeline, with the pause before it.

The page also holds the frames at the moments the voice pins (a price card landing, a
cut on a name). An agent reads that one file instead of re-deriving it, and a person can
review the voice in a browser.

### §UR93 A cached shot index of each footage file, searchable by description

Found on Jogarei's vertical Radar de Ofertas (JO333, 2026-11-29). Pinning "olha o
tamanho desse bicho" to the monster in Dolmen's trailer needed the second where the
monster first appears. Nothing in urdido or polyweave answers that. The agent pulled a
contact sheet (ffmpeg fps=2, tile), looked at it and read 41.5 s off a frame. That
second goes stale the day the store replaces the trailer.

urdido should index a footage file once and cache the index beside it, keyed by the
file's hash:

- the shot boundaries (scene detection);
- per shot, a key frame and a short description from a vision model ("a large red creature stands over the player, low angle");
- black or still stretches, and stretches with on-screen text or HUD.

A pin could then name what it wants instead of a second (`at = { find = "the big
monster" }`). `--plan` shows the shot it chose, with its frame, and the explicit second
still wins. The same index lets a shot avoid HUD text the vertical square crop would cut
in half (Blood Knot's menu, 2026-11-29). It also lets UR77's automatic window skip still
tails.

### §UR94 An upload record a running channel can work from

Jogarei TV uploads with its own `site/scripts/tv-upload.mjs` (579 lines,
d:\Git\japode\jogarei). `urdido upload` sends a cut, its thumbnail, captions and
playlist entry under a quota plan, but only for a cut built from a `video.toml`
(`upload.py` `plan`), and refuses a cut already uploaded. A running channel also needs:

- an outside MP4 with its title, description, chapters, thumbnail and .srt as files;
- scheduling (`publishAt`), e.g. a program's Shorts one a day across a week;
- a read-back (privacy, length, processing) into the record, after Studio changes it;
- a new title and description for a published video;
- retiring a video (unlist or delete) and pointing its record at the replacement.

The quota ledger is wrong today: `upload-quota.json` is kept per build folder, while
YouTube counts units per Google Cloud project, so two videos never share the count.

What urdido should do: these operations read and write the existing
`<name>.<l>.upload.json` record, extended rather than replaced, from a `video.toml` or
an outside cut. The ledger moves beside the credentials folder, which is per project.
Tests: `publishAt` refused unless `private` and in the future; delete refused without a
flag of its own beyond `--execute`; the units of `videos.update`, `videos.list` and
`videos.delete` booked. Jogarei would keep only the per-program glue.

### §UR95 A take that ends cut is refused

Jogarei TV voices its hosts with VoiceStudio/VoxCPM2 (`site/scripts/tv-voice.mjs`,
d:\Git\japode\jogarei). Whisper heard every clip back and still passed Tuki ending "anos
noventa" as "anos no" and "muito gostosa" with no close: Whisper writes a cut word back
from context. Fourteen such sentences are on air (JO375).

Jogarei shipped JO374 (`site/src/lib/tv-endings.js`, tests in `site/tests/tv-endings.test.js`), two measures over the take's samples and word times:
- the last word's length per syllable: a whole word lasts 0.10 s a syllable or more, a cut one 0.02-0.05;
- the closing fall: the pitch of the last 300 ms against the sentence's median, in semitones, held to the voice's own norm (Tuki closes a median 6.1 down, Capi closes level).

`prosody.py` measures range, rate and the last 0.4 s, but `findings` only flags a
question that falls, and it lists for review, never refuses.

What urdido should do: add both measures to `prosody.measure`, with bounds learned per
voice from `approved.json` as the others are. A cut last word is refused at `prepare`
and reported at `check`; a statement that fails its voice's fall is listed. Tests: a
last word written in digits (`syllables("90")` counts 1: count the spoken form); a
one-syllable last word; word times from either transcriber; a voice with fewer than
`ENOUGH` approved takes measures the cut word and skips the fall. tv-endings.js and its
fixtures are the starting point.

### §UR96 Where a clip's closing card starts

A store trailer ends on a card (logo, price, "wishlist now"). urdido plays it in two
ways today: `footage_shot` (`assemble/video.py`) loops a clip shorter than its shot with
`-stream_loop -1`, so the card shows before every repeat, and a shot whose span runs to
the clip's end shows it once. `at = "auto"` (`window.py`) avoids black and still spans,
and an end card is often animated, so it is no freeze.

Jogarei TV hit the same: a chapter loop repeated a card in a 2026-12-01 render. It
measures cards itself (`site/scripts/tv-cuts.mjs`, ffmpeg scene changes) and confirms
each by eye (JO372); 13 are confirmed in `data/tv/programas/*.json` under
`cortes[game].card`.

What urdido should do: an `end` field in the footage index (`footage.py`) naming where
the closing card starts and how sure it is, read from the last shots and from UR93's
per-shot description where it is there. `footage_shot` loops and `auto` chooses only
before it. The index gains a version, so an index cached before the field exists is
measured again rather than read without it (it is keyed by sha alone today). Local files
only: a trailer served as HLS waits on fetching, set aside in UR77. Jogarei's 13
confirmed cards are the set the detector is measured against.

### §UR97 Finished-cut checks on an outside MP4

Jogarei TV renders its programs with its own Playwright + ffmpeg pipeline
(`site/scripts/tv-video.mjs` in d:\Git\japode\jogarei). On 2026-12-01 the owner watched
the re-rendered Raider Kid Análise whole and found a trailer end card repeated on every
chapter loop and two sentences ending cut. Jogarei filed JO376 for a review sheet.

Of urdido's checks, only `qa.report` (flashes, loudness, true peak) and `shorts
--measure` read an MP4 alone. `repetition.py` and `pauses.py` read the declaration's
beats and source spans before encoding, and a cut ending is measured on a take (UR95),
not on a mix under music. So a review of an outside cut needs inputs beside the file,
each check named by what it reads:

- the MP4: flashes, loudness, true peak, frozen stretches;
- segments with their source file and span: repetition, and a span running into a clip's end card (UR96);
- the takes with their word times: cut endings and the closing fall (UR95).

What urdido should do: `urdido review <file.mp4>` taking those inputs as one JSON, every
input optional and each check it cannot run named as skipped, writing a sheet beside the
file the way `review.py`'s `scene_sheet` does (a frame at each segment start and
finding, linked to its second). Jogarei's JO376 would then call it.

### §UR98 A picture rendered elsewhere, finished by urdido

Jogarei TV's picture is a web page: `site/src/pages/tv/index.astro` in `?gravar` mode
draws the hosts, cards and tickers, and `site/scripts/tv-video.mjs` (711 lines,
d:\Git\japode\jogarei) steps it under a fake clock with Playwright into PNG frames, then
does with ffmpeg what urdido does: trailer cuts under the frames, voice, stinger and
music mixed with ducking, mastering to -14 LUFS / -1 dBTP (copied from `audio/mix.py`),
the .srt and the chapters.

The gap is general: any picture rendered outside urdido (a page, Remotion, Blender) gets
none of urdido's mix, mastering, captions, chapters, description, stale-cut detection or
checks. urdido does not drive a browser itself (`page.py` hands filming to polyweave's
web capture), and there is no `urdido.sources` entry point: `build` picks a pipeline by
`kind`.

What urdido should do: a built-in source kind whose picture is given: a video or a frame
sequence, alpha allowed, laid over footage spans the timeline declares. The timeline
(segments, takes, footage spans, music) comes from `video.toml` or a JSON the consumer
writes. The rest of the build (mix, master, captions, chapters, Shorts, upload) is
urdido's. Stepping a page by a clock stays with the consumer, or with polyweave's
capture. Tests: a frame count that disagrees with the timeline's length is refused; a
frame rate is declared, never guessed.

## Block E — The site (urdido's front door for a product manager)

### §UR100 The hero shows a real video and its declaration

A product manager believes what they can watch. The hero puts two things side by side:
on the left the `video.toml` (and a few lines of `script.json`), on the right the video
urdido built from them, playing muted with its captions on, with a "becomes" arrow
between them as modelado's photo-to-model hero has.

The video is built by urdido itself, from `examples/first-video` grown into something
worth watching or from a published marketing cut whose owner agrees, and it is never
committed: media stays out of git, so the build fetches it from a release asset or
embeds the published upload, with a poster frame for the prerendered page. Under it,
three measured facts the build reports (length, takes, languages) replace adjectives. If
no real cut is ready, the task waits rather than show a mock-up. A candidate exists on
the owner's disk: marketing's `turing/wordpress/video/story-30s.pt-BR.mp4`, a 30-second
teaser built by urdido (8.6 MB); it needs the owner to agree and publish it (or an
English cut) where the page can fetch it. The "What you can make" cards (UR102) show no
poster yet for the same reason; a published cut's poster goes on its kind's card too.
