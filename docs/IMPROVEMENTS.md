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

### §UR74 Dissolves as OTIO transitions in the Resolve project

Met on marketing's VM14 (2026-11-24). The Turing WordPress demo's Resolve project
(`urdido build video.toml --language pt-BR --project`) holds 60 clips and 8 chapter
markers, and 40 of the clips carry a `dissolve` in their `videomaker` metadata, which
the MP4 render reads. The `.otio` has no `otio.schema.Transition`, so DaVinci Resolve
imports straight cuts where the video dissolves.

It is not a drop-in. The plan puts recording on V1, cards on V2 and shots on V3 with
gaps between (`timeline.py`), and a dissolve happens where a piece hands over to one on
another track, rendered as a still faded over it. The metadata names stills, not a
length: the 0.5 s is hard-coded (`assemble/video.py`, `cuts/render.py`), and `from_plan`
drops dissolves for chapter plans.

So the export (`urdido/export/resolve.py`) needs the dissolve's length in the plan, and
each dissolve's two pieces on one track, overlapped and trimmed as an OTIO `Transition`
(`SMPTE_Dissolve`) expects. The MP4's timeline stays the source of truth.

Push-ins and time maps share the gap: the plan records no effects, so the export carries
none, though `resolve.py` says Resolve "does not read" them. Export them as metadata at
least, and correct that sentence.

Tests: recording to card and back, a shot with no footage past its end, a piece under 1
s, the first and last piece, the plan round trip, and one transition per declared
dissolve with the timeline's length unchanged.

**Done when** the WordPress demo's project imports into Resolve 21 with its dissolves in
place (marketing VM14 checks it).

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
5. Refuse a build for a commercial channel when any take came from a non-commercial engine. VoiceStudio's default engine, OmniVoice, has CC-BY-NC weights; VoxCPM2 is Apache-2.0.

### §UR76 Shorts from an outside video

Reported from Jogarei (japode/jogarei, JO141, 2026-11-25). Jogarei TV renders each
program as a 1920x1080 MP4 with its own tool: cards, trailer cuts, voice and music
mixed, one chapter per game. The task was one vertical Short per game, and its design
said to try `urdido shorts` first. It could not, and wrote its own ffmpeg reframe.

The gap is wider than an outside MP4. `urdido shorts` reads a plan, the picture without
titles and a mix WAV (`shorts.py`), and the plan must have the explainer's shape
(`segments`, `shots`, `length`). So it only runs after an explainer build; a scenes or
chaptered video has its own cutter (UR48). `docs/specs/declaration.md` lists `plan`,
`picture`, `mix` and `cut` by name only, and the schema types them as any value
(`declaration.py`).

The bounds are already separable: the title, hashtag and length rules (`check`), the
encoded-file limits (`bounds`, `measures`: under 60 s, loudness within 1 LU, true peak
under -1 dBTP, a frozen end of at most 0.5 s) and the captions' safe area.

What urdido should offer:

- an input contract a video plus a word-timed transcript satisfies, with segments
  (start, length, title, description), standing in for plan, picture and mix;
- the bounds as a command of their own on any MP4;
- value shapes for every `[shorts]` key in the schema, so the generated reference
  documents them.

Tests: a source with its own mixed audio, one already vertical, one over 60 s, a missing
transcript, and the explainer path unchanged.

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

### §UR78 A presenter overlay driven by the narration

Jogarei TV is presented by two drawn characters, a capybara and a toucan, on screen
while they talk. Each is a set of sprites by pose (neutral, pointing, celebrating,
surprised) and mouth (closed, half, open, emphasis), site/public/tv/capi/*.webp, with
its motion in data/tv/hosts/<host>.json: breath, sway, a settle and a burst for
reactions. The page picks the mouth from the voice's level and the pose from the line,
and tv-video.mjs records it.

urdido draws cards, labels and push-ins, but nothing on screen follows the narration:
there is no presenter layer, so this project cannot move its videos to urdido without
losing its hosts.

What urdido needs: a presenter overlay declared per speaker (its sprite set, where it
sits, its motion parameters), its mouth driven by the take's loudness or word times, its
pose by a cue in the script (or a rule: pointing when a card enters), and hidden on the
lines it does not read. A later step may take layered art (blinking, visemes), as
jogarei's own deferred JO185 describes; the sprite version comes first.

### §UR79 Upload a cut to YouTube with its captions

Jogarei uploads its own videos: site/scripts/tv-upload.mjs sends each program's video,
title, description, thumbnail and playlist through the YouTube Data API, as private,
unlisted or public by a settings file. tv-update.mjs keeps a queue, uploads at most
three a run (each upload spends 1600 of the 10 000 daily units) and drops a video after
three failures. No caption track is sent; jogarei's JO202 adds an SRT built from the
voice's word times.

urdido writes everything an upload needs (the MP4, the thumbnail checked against its
title, the description with chapters, the SRT and VTT) and stops there: `publish` writes
the transcript where it is published, and the upload is done by hand in Studio or by
each adopter's own script.

What urdido needs: `urdido upload video.toml`, which sends the cut, title, description,
thumbnail and the caption tracks of each language (captions.insert, 400 units each) with
the privacy and playlist declared, records the video id beside the build, refuses a
second upload of the same cut, and plans the run against the day's quota. The OAuth
client and token stay outside the repository, in a folder the user names. The Google
client is an extra (`urdido[youtube]`), refused by name through `urdido.extras.require`.

### §UR80 Several narrators in one script

Jogarei TV (jogarei, site/scripts/tv-voice.mjs) has two hosts with their own voices:
Capi and Tuki, each a VoiceStudio clone. A program is read by one of them, and a duel by
both: Capi reads the round cards and defends game 1, Tuki answers for game 2. The host
of each line is declared in the roteiro, and each clip is cached under the speaker's
profile.

urdido's narration has one `voice` and one `model` per script (`prepare.py`), and
`Takes.current` (`narration.py`) compares every take with that script-wide voice. A
take's provenance already records the voice that read it; what is missing is a speaker
per line. polyweave's `voice.lines` also reads one voice and one delivery per lines
file.

What urdido needs: a speaker per line in the script (default the script's voice), the
speakers declared once with their voice, model and tempo, `current()` comparing each
take with its line's speaker so a change of speaker is a retake, and captions that can
tell speakers apart (an optional name or colour per speaker). `prepare` groups the lines
by speaker and calls `voice.lines` once per group, which needs no polyweave change.

Independent of UR75: an ElevenLabs video with two voices needs it too. UR83's direction
per line goes through the same grouping, so it builds on this.

### §UR81 Storyboards expanded from a data file of items

Jogarei TV makes its programs from data: one JSON file per program
(data/tv/programas/<id>.json) lists the games, a hook and a host line per game, and the
program's kind (a themed block, a top 10, a one-round duel, a trip from city to city, a
showcase of stills, a one-game analysis). Fifty-eight programs exist and one is added
per production run. Every program of a kind has the same structure: an opening card,
then per game a card (cover, title, studio, hook), the line and the clip.

In urdido each video is a declaration plus a storyboard of beats written per take
(illustrated) or a shots file (explainer). A series of fifty programs would need fifty
hand-written storyboards, or a generator outside urdido, which is what tv-video.mjs is.

What urdido needs: a source kind, or a storyboard template, that expands a data file of
items into beats. The template declares the segment once (its card layout and the fields
it reads, the line and the clip), and the data file gives the items. The existing checks
then run on the expanded storyboard, so a missing field or licence is refused per item.
Plus one command that builds every item file of a folder that changed since its last
build.

### §UR82 A card showing a claim's value at its word

Found on Jogarei's Radar de Ofertas pilot (JO312/JO333, 2026-11-28 and 29): a short that
shows three games on sale, each with its name, studio, genre, sale price, old price
struck through, discount and the date the price was checked. Codex and then Claude drew
each card as hand-written ASS events, placed from the Whisper onset of the word after
"caiu pra" or "saiu por", sized by hand for 16:9 and again for 1080x1920, with the
checked date typed by hand (it went stale between two builds) and nothing comparing the
price on screen with the price spoken.

Most of the checking exists as claims. `claims.py` has a `statistic` kind that needs an
exact word anchor in the take and a `valid_until` date it refuses past, which is the
stale checked date. Cards timed to a word exist too: the explainer's callouts
(`show`/`def`) and the keywords layer (`keywords.py`).

What is missing, stated for any figure rather than a price: a card drawn from a claim,
showing its value (and optional fields such as an old value, a change and the date it
was checked) from the video's styles in the frame's safe area of each cut, entering at
the claim's anchor word; and a check that the number spoken at that anchor is the
claim's value, refusing the build when they disagree. A sale price, a benchmark figure
or a release date are all such a card.

UR81's data items are where a series would declare these claims.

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

### §UR84 Footage moments meeting narration words

Found on Jogarei's Radar de Ofertas pilot (JO312/JO333, 2026-11-28 and 29). The gag in
the Barro F25 segment is the host shouting "acelera, carrinho!" as the race's countdown
shows GO!. The owner had said the speech and the picture were out of sync.

urdido's `[anchors]` pin a scene to a narration word, but a shot's footage still starts
at a second typed in the shots file. To land a moment inside the footage (GO! at 6.0 s
of the trailer) on a word, the start second was computed by hand from the take's Whisper
words: start = 6.0 − (onset of "acelera" − onset of the shot). The same sum placed the
monster shot under "olha o tamanho desse bicho". It is in
`.cache/tv/video/piloto-ofertas/vertical/montar.py` in the Jogarei repo, and every
retake moves the words and redoes the sum.

urdido should let a shot declare a moment in its source (`at = 6.0`) and the narration
word it must meet, solve the shot's start from the take, refuse in `--plan` when the
footage before or after that moment is shorter than the shot, and report the drift after
a retake.

Today the explainer clamps instead of refusing: `begin = min(at, length - dur * speed -
0.05)` (`pipelines/explainer.py`) moves a shot earlier when its footage is short, which
the solved start must replace with a refusal. The explainer's `callouts()` already finds
a word in each take; the solve reuses it. UR77's automatic window sets the same `at`.

### §UR85 Cards placed before a retention drop

Found while shipping UR3 (2026-11-29). `[endscreen] cards` takes each card's `at` in
seconds typed by hand, and the rule it keeps is that a card goes just before a drop on
the retention curve, never on a peak. `urdido retention` (UR69) already reads a
published video's Studio curve against its cut and names each drop with the sentence
heard there, so the person setting the cards reads one report and copies a second into
another file.

Let a card name a drop instead of a second: `at = "drop:1"` (the largest drop in the
retention report beside the cut) or a second as today. The build reads the report
`urdido retention` wrote for that video and language, places the card a few seconds
before the drop's start, and refuses a card whose report is missing or older than the
cut. A new video, with no curve yet, keeps typed seconds.

Tests: a report with two drops and two cards, a missing report refused by name, a report
of an older cut refused, a drop that falls inside the end screen refused as today.

### §UR86 Cards without words

Found while shipping UR65 (2026-11-29). `languages.cards` checks each declared language
only where the cards declaration has a `words` table, because the illustrated test
fixtures declare a theme alone and stop before anything renders. But the scenes pipeline
builds `ScenesVideo(words=cards["words"][self.language])` for scenes and illustrated
sources alike (`pipelines/scenes.py`, and `preview.py`), so a real cards file without
`words` passes `urdido check` and the build dies on `KeyError: 'words'`.

Decide per kind what the cards need: a scenes video draws its cards from the words (the
chapter pill, the brand, the closing links), while an illustrated one may draw none but
still passes `words` to `ScenesVideo`. Either the illustrated path stops reading `words`
when it draws no word card, or `check` requires `words` for the kinds that read them,
and the fixtures declare it.

Tests: a scenes declaration whose cards lack `words` refused by `check` with the file;
an illustrated one that draws no word card built without it.

### §UR87 Takes timed by their sound, overlaps refused in the plan

Found on Jogarei's vertical Radar de Ofertas (JO333, 2026-11-29). The owner heard two
voices on top of each other at 0:25 of the cut.

The edit placed each sentence after the previous one's last word as Whisper timed it.
Whisper compresses the words it writes as digits: "R$ 99,00 para R$ 9,90, 90% de
desconto" got 1.2 s of word times for about 4 s of speech. The next take started while
the price was still being said. Nothing measured the takes themselves, and nothing
compared one take's end with the next one's start.

urdido should time a take from its sound, not its transcript: the first and last sample
above a declared level (silence detection on the mastered file). From those, `build
--plan` should:

- refuse two takes that overlap on the timeline, naming both lines and the seconds;
- refuse a pause shorter than the declared breath;
- list every pause it placed.

Word times stay for captions and for pinning moments (UR84), never for where a take
ends.

### §UR88 Normalised comparison of heard and written words, with a pronunciation lexicon

Found on Jogarei's Radar de Ofertas (JO312/JO333, 2026-11-28 and 29). Comparing what
Whisper heard with the script went wrong in both directions.

False alarms, which spent two extra takes each:

- "Barro efe vinte e cinco" heard as "barro F25";
- "século dezenove" heard as "século XIX".

Real faults that passed, or were caught only by reading the log:

- "Dólmen" heard as "Domem";
- "E o preço, mano" heard as "E aí, é preço, mano";
- "nem dá dois reais" heard as "e ainda R$ 2,00";
- "dez reais" heard as "mentiras".

urdido should normalise both sides deterministically before comparing:

- numbers written and spoken ("um real e setenta e quatro" = "R$ 1,74", "noventa por cento" = "90%");
- roman numerals;
- letters spelled out ("efe" = "F");
- accents and case.

It should also read a pronunciation lexicon per project: for each name, the heard forms
that pass ("Dolmen", "Dólmen") and those that refuse ("Domem").

The answer names only the words that differ, with their times, and refuses a take with
any, so a person never reads the whole transcript to find them.

### §UR89 Prosody measured per sentence against the voice's profile

Found on Jogarei's Radar de Ofertas (JO312/JO333, 2026-11-28). The owner judged the
host's reads by ear: "parece que ele está lendo um texto sem empolgação". Each judgment
cost a listening pass and a new round of takes.

That judgment can be measured per sentence:

- the pitch range (F0, e.g. with pyin);
- the speech rate (syllables per second);
- the loudness contour;
- the pauses inside the sentence;
- the movement at its end: a "!" lifts energy, a "?" rises.

urdido should:

- keep a profile per voice, the ranges its accepted takes fall in, recorded from takes the owner approved;
- refuse a sentence whose pitch range is narrower than the profile's floor (a monotone read), or whose rate is above its ceiling (rushed);
- refuse a "?" line that ends falling.

Each refusal names the sentence, the measure and the range it missed.

The point is not to replace the owner's ear. A take that would obviously fail it should
never reach them.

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
