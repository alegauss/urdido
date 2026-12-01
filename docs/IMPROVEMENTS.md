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
- score each with the checks that exist: the words heard (the normalised comparison), the last word whole (Jogarei's hiss test: an s, z or x ending must show energy above 4.5 kHz), the prosody profile, and the measured length;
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
d:\Git\japode\jogarei) although `urdido upload` already sends a cut, its thumbnail,
captions and playlist entry with a quota plan. It cannot switch because `urdido upload`
only takes a `video.toml` and the cut urdido built, and lacks what a running channel
does after the first upload:

- send an outside MP4 with its title, description, chapters, thumbnail and .srt given as files;
- schedule (`publishAt`), as Jogarei spreads a program's Shorts one a day across a week;
- read a video back (privacy, length, processing) into the record, as `tv-upload sync` does after the owner makes a video public in Studio;
- change the title and description of a published video (`--retitle`);
- retire a video (unlist or delete) and point its record at the replacement, as Jogarei does after a copyright claim makes it re-render the cut with the trailer silent (`tv-claims.mjs`, `revalidate-video.cmd`).

What urdido should do: an upload record per video that these operations read and write,
usable from a `video.toml` or from an outside cut, with the same quota ledger. Jogarei
would then keep only the per-program glue.

### §UR95 A take that ends cut is refused

Jogarei TV voices its hosts with VoiceStudio/VoxCPM2 (`site/scripts/tv-voice.mjs`,
d:\Git\japode\jogarei). Whisper hears every clip back and still passed Tuki ending "anos
noventa" as "anos no" and "muito gostosa" with no close: Whisper writes a cut word back
from context, and a number it writes in digits cannot be compared at all. Fourteen such
sentences are already on air (JO375).

Jogarei shipped JO374 (`site/src/lib/tv-endings.js`, tests in `site/tests/tv-endings.test.js`), two measures over the take's samples and word times:
- the last word's length per syllable: a whole word lasts 0.10 s a syllable or more, a cut one 0.02-0.05;
- the closing fall: the pitch of the last 300 ms against the sentence's median, in semitones, held to the host's own norm (Tuki closes a median 6.1 down, Capi closes level, so only a host whose norm is a fall is measured).

urdido's `heard.py` compares words and `prosody.py` flags flat, rushed or
falling-question sentences, but neither refuses a take whose last word is cut short or
whose statement fails to fall the way that voice falls. UR90 would score several takes;
this line is the gate on one take, for every engine.

What urdido should do: refuse at `prepare` (and report at `check`) such a take, with
both measures in the report and the bounds learned per voice from approved takes, as
prosody's are. tv-endings.js is a starting implementation.

### §UR96 Where a clip's closing card starts

Jogarei TV cuts store trailers (Steam HLS) to fit each spot and must stop before the
trailer's end card (logo, price, "wishlist now"), which repeated on every loop of a
chapter in a 2026-12-01 render. Jogarei measures this itself in
`site/scripts/tv-cuts.mjs` (ffmpeg scene changes, a proposed `card` second per trailer)
and the script writer confirms each by eye on a contact sheet (JO372); 13 cards are
confirmed so far in `data/tv/programas/*.json` under `cortes[game].card`.

urdido's footage index (`footage.py`) already finds black and still spans with
`blackdetect` and `freezedetect`, and `at = "auto"` skips them at a clip's start. It
does not say where a trailer's end card begins: an end card is often animated (a logo
that moves, a store badge sliding in), so it is no freeze, and the index answers only
for a local file, not a trailer served as HLS (fetching is set aside in UR77).

What urdido should do: an `end` field in the footage index naming where the clip's
closing card starts (and how sure it is), so a cut can stop before it and a loop never
plays it. Jogarei's 13 eye-confirmed cards and 70+ scene-cut trailers are a ready set to
measure the detector against.

### §UR97 Finished-cut checks on an outside MP4

Jogarei TV renders its programs with its own Playwright + ffmpeg pipeline
(`site/scripts/tv-video.mjs` in d:\Git\japode\jogarei). On 2026-12-01 the owner watched
the re-rendered Raider Kid Análise whole and found, by eye and ear, a trailer end card
repeated on every chapter loop and two sentences ending cut. Jogarei filed JO376 to
write a review sheet beside each render.

urdido already holds most of those checks (`qa.py` flashes, `pauses.py` held stills,
`repetition.py` reused footage, loudness and true peak, `shorts --measure` for Shorts),
but each one runs only on a cut urdido built from a `video.toml`. An MP4 another tool
made, with its word times and a list of segments, cannot be held to them, so every
consumer that renders elsewhere writes its own review.

What urdido should do: a `urdido review <file.mp4>` (or `check --measure` beyond Shorts)
that takes an outside MP4, its transcript (`{text,start,end}`) and optional segment
marks, runs the finished-cut checks it already has, and writes the same review page UR91
draws for a build (contact frames at each segment start and finding, each linked to its
second). Jogarei's JO376 would then call it instead of growing its own sheet.

### §UR98 A page driven by a timeline as the picture

Jogarei TV's picture is a web page: `site/src/pages/tv/index.astro` in `?gravar` mode
draws the hosts, cards, tickers and beats, and `site/scripts/tv-video.mjs` (711 lines,
d:\Git\japode\jogarei) steps it under a fake clock with Playwright, captures PNG frames,
then does with ffmpeg what urdido already does: cuts trailers under the frames, mixes
voice, stinger and music with ducking, masters to -14 LUFS / -1 dBTP (copied from
`audio/mix.py`, comment at L640), writes the .srt and the chapter list.

urdido's `page` films a live page with quotes highlighted, but no source kind takes a
page as the whole picture driven by a timeline. So a page-drawn video gets none of
urdido's mix, mastering, captions, chapters, description, stale-cut detection or checks,
and copies them by hand.

What urdido should do: a source kind (built in, or registered by the consumer through
the `urdido.sources` entry point) whose picture is a URL stepped frame by frame by a
clock, with the timeline's segments, takes and footage spans declared in `video.toml` or
a JSON the consumer writes. The rest of the build (mix, master, captions, chapters,
Shorts, upload) would then be urdido's, and Jogarei would keep only the page and the
roteiro.

## Block E — The site (urdido's front door for a product manager)

### §UR99 A site that sells urdido to a product manager

urdido's only public face is a README written for whoever installs it. The person who
decides whether a team adopts it is usually a product manager: someone who owns a
product, ships a release every few weeks, and watches the demo video, the release tour
and the onboarding clip go stale the day after each release, because re-cutting them by
hand costs a video editor's afternoon.

The site speaks to that person first, as a pre-sales conversation would. It opens on the
pain (videos that age with the product), shows the answer working (a video urdido built,
next to the text file it was built from), explains the four steps in words that need no
Python, turns the source kinds into use cases a product team recognises, and only then
hands over to the install and the quickstart for whoever will drive it.

It follows modelado's site so the family reads as one: a self-contained `site/`
workspace with Vite, React and TypeScript, the chrome and tokens from
`@viglet/viglet-design-system`, every word in one `content.ts`, prerendered to static
HTML with a social card, sitemap and `llms.txt`, and published to GitHub Pages under
`/urdido/` by a `site.yml` workflow that builds as the gate on a pull request and
deploys on main.

The site is English only, like modelado's. The proof on it is real: the video shown is
one urdido built, hosted outside git, since media is never versioned, and no section
shows an invented screen.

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
no real cut is ready, the task waits rather than show a mock-up.

### §UR101 The page names the pain before the tool

Pre-sales starts from the buyer's problem. Before any feature, the page states what a
product team lives with: a demo video recorded for one release shows last release's
screens by the next; a voice-over in a second language doubles the editing; a renamed
button breaks a tutorial nobody has time to recut; and the person who knew the editing
project has moved on.

Then the answer, item by item, in the same three-card grid modelado uses: the video is a
declaration in the repository, reviewed like code; a change is a line edited and a build
run, not an editor's afternoon; every language is the same declaration with its own
takes; and the checks refuse a stale or contradictory cut before anyone watches it. Each
card says what changes for the team, never which module does it.

### §UR102 How it works, and what you can make

Two sections, written for someone who will not open a terminal. The journey, in
modelado's numbered steps: write the declaration (what is said, what plays under it, in
which languages); check it, which names every mistake before anything renders; narrate,
buying the takes and hearing them back; build the video, its captions, Shorts and
thumbnail; publish, with the description and chapters written from the declaration.

Then the source kinds turned into the products a team asks for: explainer becomes
"narration over footage, a feature explained"; scenes becomes "your product filmed
screen by screen, the release tour"; illustrated becomes "an editorial piece with drawn
cards"; chaptered becomes "one recording cut into a course, with a teaser and vertical
clips". Each card links to the matching part of `docs/sources.md` for whoever will build
it, and each kind that has a real cut shows its poster frame.

### §UR103 Why the video can be trusted

A product manager who publishes a video answers for it. The trust section shows what
urdido catches so the owner does not have to: a sentence that points at something no
shot shows, two labels that collide, a take that drifts from the script, a cut built
from stale inputs, a misspelled key named with the nearest valid one. Each item is drawn
from `docs/checks.md`, phrased as the mistake it prevents.

Beside it, the rule that sets urdido apart: nothing on screen is staged. A scene is the
product working on a clean instance, a terminal is a real session replayed, and a clip
carries its licence, so what the video shows is what the product does. The section links
to the checks reference for whoever wants the full list, and makes no claim the code
does not keep.

### §UR104 The page ends on a first video

The page ends where modelado's ends on its download: a "Get started" section with two
paths. For whoever will drive it: `pip install urdido`, then the quickstart that builds
`examples/first-video` with nothing bought or recorded, shown as a short copyable block,
and a link to the declaration reference. For the manager who will hand it over: the line
that says urdido ships a Claude Code skill that writes and builds the declaration, so a
teammate can ask for a video in plain words, and the link to the repository.

The nav carries the same call ("Get started") so it is one click from anywhere. The
version shown is read from PyPI at build time, falling back to the repository when the
fetch fails, as modelado reads its latest release.

### §UR105 The site travels, and asks before it counts

A pre-sales page is mostly reached by a link pasted in a chat or found by a search, so
it must read well where it lands. As modelado does: the prerender draws a 1200x630
social card from the design system's `ogCardSvg` (eyebrow, the one-line promise, the
mark), an apple-touch icon, a sitemap and robots.txt; a SoftwareApplication JSON-LD
links the page to the alegauss.com person; and `public/llms.txt` summarises urdido for
language models with its links.

Visits are counted with Google Analytics only after the visitor allows it, through the
same `alegauss-consent` key and banner the hub and modelado share, so an answer on one
site holds for all. A `/privacy/` route says what the site and the package collect: the
site nothing without consent, the package nothing, the narration provider what its own
terms say.
