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

### §UR3 End screens and cards (was marketing VM33)

Neither the Docker nor the Scion video has an end screen or a card, so a viewer who
reaches the end of one is offered nothing from the channel, and YouTube's own suggestion
takes them elsewhere.

Rules from youtube-agent-pro's yt-endscreen and claude-youtube, read on 2026-11-12:

- the end screen covers the last 5 to 20 s, so the video's closing card leaves that space free of text;
- it points at the video that continues the subject (Docker to Scion, a Viglet demo to the next step), never just the newest upload;
- at most one video element and one subscribe element;
- 0 to 2 cards, placed just before a known drop on the retention curve, never on a peak;
- the narration's last line sets it up ("the next one is about...") instead of a bare like-and-subscribe.

The build writes, beside the description, which video the end screen points at and the
second each card goes in, so the Alexandre sets them in Studio in one pass.

### §UR4 The explainer video on video-maker (was marketing VM34)

video-maker was grown from the recorded product demo (Viglet Turing for WordPress,
Viglet Shio), and the first video of another kind went around it. The Japode Docker and
Scion videos each carry their own build.py, narration.mjs, check-takes.py, capture and
film scripts, thumbnail.py and short.py, and the two copies already differ (the Scion
one has the brand and the new Shorts rules, the Docker one does not).

What an explainer needs from the framework, all of it already working in japode/scion:

- shots from Creative Commons footage, each a source, a start second, a duration, a speed and a box that keeps an author's own text out, panned slowly;
- a web page filmed with a highlighter drawn over the quoted sentence, and a terminal session captured for real and filmed;
- callouts timed to the words said, with a one-line definition for a new term;
- a channel theme (japode/brand: fonts, colours, logo, thumbnail layout) as the cards theme is for the product videos;
- the description with chapters and the CC BY credits of the clips actually used;
- the Shorts, through `urdido shorts` (UR2), each video declaring `[shorts]`.

Done when the Docker and Scion videos are each a video.toml built by `python -m
videomaker build`, their copied bin/ scripts are removed, and the published cuts are
reproduced (the golden-check rule of Block B). This is also the condition for giving
video-maker a repository of its own: two owners, Viglet and Japode, using it.

### §UR5 A video cannot be built as a variant of another (was marketing VM68)

Where it happened: the published WordPress episode (`japode/wordpress`) lost most of its
audience between 8 s and 19 s (YouTube Studio, 2026-11-16: 94% to 58% at 8 s, under 30%
at 19 s). The owner asked for a second cut with a new opening to re-upload and compare
retention.

What was done by hand: `robocopy japode\wordpress japode\wordpress2` copied 722 MB of
footage, takes, ledgers, instance records and the whole declaration, only to change
three takes (intro, chapter-1, chapter-1-result), two scene lists in `storyboard.json`,
two highlight lists, three caption translations and one claim. A throwaway script in the
scratchpad rewrote those JSON files. From now on the two folders drift apart: any
credit, claim or source fix in one must be repeated in the other, and nothing says which
is the published cut.

What video-maker should do: let a declaration build a variant of another video, for
example `[video] base = "../wordpress"` plus overrides for the takes, scenes and
highlights that differ. It should reuse the base's media, takes and ledgers without
copying them, write its output to its own folder, and record in the review which variant
was uploaded and against which retention report it is being compared (with VM32).

Sequenced after UR33: the overlay must resolve every relative path through the base, and
about 25 call sites read `build.here` directly; UR33's declaration loader is the one
place it belongs.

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

### §UR44 Retakes through voice.lines once it can

`urdido prepare --retake` (UR7, `src/urdido/prepare.py`, `retaken`) re-buys a take whose
text is unchanged by moving the take, its `.prov.json` and its `.words.json` into
`<language>/retakes/` before asking polyweave's `voice.lines` for a quote, then putting
them back when nothing was bought. That works only because voice.lines decides "current"
from the file on disk, and it has no parameter to buy a current key again.

polyweave PW720 asks voice.lines for a `retake` list of keys that it plans as not
current, keeps the replaced take, and records the reason in the take's provenance. When
it ships, pass the retaken keys through instead of moving files, keep `--retake` and
`--retake-reason` as they are, and keep writing `retakes.json` (or read the reason back
from the provenance if PW720 records it there).

**Done when** `retaken` moves no file and the UR7 tests pass against a voice fake that
honours the retake list.

### §UR53 Page and terminal films declared

The terminal half is in urdido: `[terminal.scenes.<name>] commands`, run for real by
`urdido terminal` (`urdido.terminal`) into `terminal/session.json`, and filmed by
`js/film-terminal.mjs` with the terminal replay's window into
`footage/terminal/<scene>.webm`, the `terminal:<scene>` shots the explainer reads.

Left: the page film. Marketing's `japode/scion/bin/film-page.py` opens the post, scrolls
eased to each quoted sentence and draws a highlighter over it, refusing a sentence the
page no longer prints. It belongs in a declared visit, and polyweave's `capture.web`
cannot find a text or draw over it yet (polyweave PW721, beside PW704's eased scroll).
Once it can, a video declares each quote as a visit (the URL, the sentence, the hold)
and a `[[record.step]]` runs `capture.web` for it into `footage/page/<scene>.webm`.

Then marketing drops Scion's and Docker's `bin/film-page.py`, `capture-terminal.py` and
`film-terminal.py` for declared `[terminal]` scenes and visits (a marketing task once
this ships).

Done when the Scion video's page and terminal shots are made from its declaration.

### §UR64 Every cut in one build, and a stale cut named

Met on marketing's VM20 (2026-11-23): the Viglet Shio promo's scenes were filmed again
on 2026-11-18 and its long cut rebuilt then, but the three Shorts kept their cuts of
2026-11-10 and 2026-11-14 because each Short is its own `urdido build ... --cut
short:<c>` call and nothing said they were older than their inputs. Bringing a language
up to date took four commands, one per cut, typed by hand in a loop.

Build every cut a declaration names in one call: `urdido build <video.toml> --language
pt-BR --cut all` (or the default when `[shorts]` is declared) builds the full cut, then
each Short from `shorts.json`, sharing the planned timeline and the scene parts instead
of planning once per cut. The answer lists each output with its duration and whether it
was rebuilt or already current.

Each output's `.qa.json` (or a sibling stamp) already records input hashes; compare them
with the current inputs and skip a cut whose inputs did not change, so the all-cuts call
is cheap to repeat. `urdido check` reports a cut whose recorded inputs differ from
today's as stale, which is what would have caught the old Shorts.

**Done when** one command rebuilds the Viglet Shio promo's pt-BR long cut and its three
Shorts, a second run rebuilds nothing, and `check` names a Short built before its
scenes.

### §UR65 A declared language every per-language table must carry

Met on marketing's VM21 (2026-11-23): the Viglet Shio promo declares `languages = {
"pt-BR", en }` in `video.toml`, but its `demo/cards.json` had words for pt-BR only.
`urdido check video.toml` answered "passes", and `urdido build --language en` then died
in `pipelines/scenes.py` with a bare `KeyError: 'en'` on
`cards["words"][self.language]`, after the English scenes had been filmed and the takes
bought.

`check` reads the cards declaration already; it should compare its `words` keys against
the languages `[video] languages` names (and the narration script's languages) and
refuse each missing one by name: "cards: no words for en (demo/cards.json)". The build
should raise the same refusal instead of a traceback, so the message names the file to
fix.

The same comparison fits any per-language table a declaration points at: the narration
script's lines, `pronounce`, the opening's pace and proof.

**Done when** `urdido check` refuses a declaration whose cards lack a declared language,
naming the file and the language, and `build` gives that refusal instead of a KeyError.

### §UR66 A bought take is never left without its word times

Met on marketing's VM21 (2026-11-23): after ten English takes of the Viglet Shio promo
were bought, `urdido build --language en` refused with "chapter-1: missing word times;
run urdido.narration_words". That names a Python module, not the command a person types
(`urdido words video.toml --language en`), and nothing before the build said the takes
had no word times: `check` passed and the purchase ended with "10 take(s) bought".

The refusal should print the exact command, with the declaration and language filled in.
`urdido check` should list each take whose `words.json` is missing or bound to another
hash, with the same command. Where urdido drives the purchase (`prepare`), transcribing
the takes it just bought is part of the same step, so a bought take is never left
without its times.

**Done when** a take bought without word times is named by `check` with the command that
fixes it, and the build's refusal spells that command for the declaration at hand.

### §UR72 A recording folder per language

Met on marketing's VM89 (2026-11-24). The Turing WordPress demo records one chaptered
story per language (the pt-BR store, then the English one), and `chapters.json` records
which language it holds, but `[source] folder = "<recordings>/story"` is one folder for
both. Recording English overwrites the pt-BR `story.webm`, so the pt-BR cut can be
rebuilt only until the next English recording. The session copied `recordings/story` to
`recordings/story-pt-BR` by hand before recording English.

Let `[source] folder` (and `vertical_folder`) be a table keyed by language, as UR67 and
UR68 did for anchors and descriptions: `folder = { en = "<recordings>/story-en", "pt-BR"
= "<recordings>/story-pt-BR" }`. The build reads the folder of the language it builds,
and the check refuses a recording whose `chapters.json` language is not the one its
folder is declared for. The recording side (the plugin's `tests/e2e/marketing.mjs`)
needs the same per-language folder, which is the Turing repository's half.

**Done when** both languages' recordings live side by side and each language's cut
builds from its own, with no copy by hand.

### §UR73 The funnel read from Studio's content export

Met on marketing's VM32 (2026-11-24). The funnel review of the Japode videos read
Studio's content export (`Dados da tabela.csv`: duration, views, watch hours,
subscribers, thumbnail impressions and click-through per video) with a script written in
the session's scratchpad, because urdido reads the retention curve (UR69) but not the
rest of the funnel.

Add `urdido funnel <content.csv>`, beside `urdido retention`: for each video, the
average percentage viewed (watch hours / views / duration), the views that came from
thumbnails (impressions × click-through), subscribers per view, and the first broken
link read in order, with the thresholds youtube-agent-pro and claude-youtube give
(impressions under about 1,000 in the first week, click-through under 3 to 4%, average
viewed under 40%, subscribers per view under 0.1%). A Short (60 s or less) is read
without click-through. With the traffic-sources export it also names a source above 60
to 80% of the views.

The thresholds are heuristics: the report says which one it applied, and the text it
prints is what the review in visibility's drafts quotes.

**Done when** `urdido funnel` reproduces the VM32 review's table and verdict
(impressions first, for the Scion, Docker and WordPress videos) from the same export.

### §UR74 Dissolves as OTIO transitions in the Resolve project

Met on marketing's VM14 (2026-11-24). The Turing WordPress demo's Resolve project
(`urdido build video.toml --language pt-BR --project`) holds 60 clips and 8 chapter
markers, and 40 of the clips carry a `dissolve` (in/out seconds) in their `videomaker`
metadata, which the MP4 render reads. The `.otio` has no `otio.schema.Transition` at
all, so DaVinci Resolve, which reads only the timeline's own schema, imports straight
cuts where the video dissolves.

When the project is exported (`urdido/export/resolve.py`), turn each clip's declared
dissolve into an OTIO `Transition` (`SMPTE_Dissolve`) between it and its neighbour on
the same track, with in/out offsets from the metadata, trimming the neighbouring clips'
ranges by the overlap as OTIO expects. The source of truth stays the MP4's timeline; the
transition is how the copy says it. A dissolve against a gap (the opening card fading
in) becomes a transition from the gap, or is reported as a limit of the copy in the
README if Resolve refuses it.

A test reads the exported `.otio` and counts one transition per declared dissolve, with
the neighbours' durations still summing to the timeline's length.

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
- Word times come from ElevenLabs Scribe (`providers/scribe.py`, `narration_words.py`) with `ELEVENLABS_API_KEY`.
- The credit line is fixed text: "Narração e trilha geradas com ElevenLabs." (`publish/strings.py`, `shorts.py`). It would be false for a VoiceStudio take.

**What urdido should do.** Once polyweave voices lines through VoiceStudio (polyweave PW729):
1. Let `prepare` choose a service that costs nothing, planned by time instead of price.
2. Declare the voice as a VoiceStudio profile plus `engine` and `seed` in `video.toml`, and accept WAV takes.
3. Take word times from a local transcriber. polyweave's `sound.speech` already times words with faster-whisper (polyweave PW703), and VoiceStudio's `/v1/audio/transcriptions` with `timestamp_granularities[]=word` does too.
4. Write the credit line from the service and engine each take records.
5. Refuse a build for a commercial channel when any take came from a non-commercial engine. VoiceStudio's default engine, OmniVoice, has CC-BY-NC weights; VoxCPM2 is Apache-2.0.

### §UR76 Shorts from an outside video

Reported from Jogarei (japode/jogarei, JO141, 2026-11-25). Jogarei TV renders each
program as a 1920x1080 MP4 with its own tool (site/scripts/tv-video.mjs): cards, trailer
cuts, voice and music already mixed, and one chapter per game whose times come from the
TV's timeline. The task was one vertical Short per game, and its design said to try
`urdido shorts` first.

It could not be used: `urdido shorts` cuts from a video.toml that urdido builds, and
nothing in docs/specs/declaration.md says how to point it at an MP4 urdido did not make,
nor what `plan`, `picture`, `mix` or `cut` hold (the [shorts] keys are listed by name
only). So Jogarei wrote its own reframe, a few lines of ffmpeg in
site/src/lib/tv-shorts.js and tv-video.mjs --shorts: each game's stretch cut from the
program MP4, the 16:9 picture at full width over a blurred copy, no title text yet.

What urdido could offer instead: a Shorts source that takes an existing MP4 plus a list
of segments (start, length, title, description), and applies the same bounds UR2 holds
the Japode Shorts to (length, loudness, true peak, frozen end, safe areas), with the
title text drawn in the safe area. And the [shorts] keys documented with their value
shapes, so an adopter can tell whether a case fits before reading the code.

### §UR77 Shots from a trailer URL, with an automatic window and a credit

Jogarei TV airs third-party game trailers: each program shows eight to ten Steam
trailers, read from the catalogue's store URLs. site/scripts/tv-cuts.mjs measures every
trailer and chooses the stretch that airs (283 measured on 2026-11-26), and the page
credits each clip to its game and studio.

urdido's explainer reads footage only from `<footage>/src/<id>.mp4` with a start second
chosen by hand in the shots file. A video made of other people's trailers would need
each one downloaded, inspected and trimmed by hand, and nothing chooses where a
trailer's real footage starts (after logos, a black lead-in, a rating card) or where it
is loud or quiet.

What urdido needs:

- a shot whose source is a URL (an MP4, HLS or DASH stream), fetched once into the
  footage cache with its origin and date;
- an automatic window: skip black frames, still cards and logo intros, keep a stretch of
  the asked length, reported in `--plan` so a person can override it;
- a credit per clip (title, owner, store link) that the description and an on-screen
  label both use, refusing a clip with none, as UR8 does for a thumbnail picture.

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
client and token stay outside the repository, in a folder the user names.

### §UR80 Several narrators in one script

Jogarei TV (jogarei, site/scripts/tv-voice.mjs) has two hosts with their own voices:
Capi and Tuki, each a VoiceStudio clone. A program is read by one of them, and a duel by
both: Capi reads the round cards and defends game 1, Tuki answers for game 2. The host
of each line is declared in the roteiro (`"host": "cohost"` on a program, the defence's
second line always Tuki's), and each clip is cached under the speaker's profile.

urdido's narration has one `voice` and one `model` per script (prepare.py), so a take
has no speaker and a two-voice video cannot be declared. Jogarei keeps its own reader
for that reason.

What urdido needs: a speaker per line in the script (default the script's voice), the
speakers declared once with their voice, model and tempo, a take's provenance carrying
its speaker so a change of speaker is a retake, and captions that can tell speakers
apart (an optional name or colour per speaker). Depends on UR75 for the local voice, but
is its own change: an ElevenLabs video with two voices needs it too.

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

### §UR82 Item cards bound to a spoken price

Found on Jogarei's Radar de Ofertas pilot (JO312/JO333, 2026-11-28 and 29): a short that
shows three games on sale, each with its name, studio, genre, sale price, old price
struck through, discount and the date the price was checked.

None of that is a urdido concept. Codex and then Claude drew it as hand-written ASS
events (`montar-persona.py`, then `vertical/montar.py`), placing each card from the
Whisper onset of the word after "caiu pra" or "saiu por", and burned it with ffmpeg
after the cut, the "PW733 workaround" the ASS header names.

What went wrong or took hand work:

- each card's position and size picked by hand for 16:9 and again for 1080×1920;
- the price's appearance timed by regex over the take's words;
- the checked date typed by hand, which went stale between two builds;
- nothing compared the price on screen with the price spoken.

urdido should declare an item card (title, subtitle, a price block with old price,
discount and checked date) bound to a narration word, drawn from the video's styles in
the frame's safe area, refusing a build when the spoken number and the card disagree or
the checked date is older than a declared limit.

### §UR83 Per-sentence takes with a delivery direction

Found on Jogarei's Radar de Ofertas pilot (JO312/JO333, 2026-11-28 and 29). The owner
heard the first cuts and said the host "parece que está lendo um texto sem empolgação",
and that the line about the next game was out of sync with the picture.

Two causes, both outside urdido's reach today:

- Each block was read as one take of four or five sentences. The voice ran them together, so a cut or a price card could only follow the whole take, not the sentence that names the game or says the price.
- The delivery came only from the clone's reference. VoiceStudio's `--instruct` (VoxCPM2 controllable cloning) takes a direction per line ("hold the breath, then shout acelera carrinho like a race caster"), which is what made the reads sound alive. ElevenLabs has its own per-take knobs (`style`), fixed per voice in urdido.

The JO333 workaround lives in `.cache/tv/video/piloto-ofertas/vertical/` of the Jogarei
repo: `falas.json` holds one sentence per line with its direction, and `gerar-voz.py`
reads each sentence alone, hears it back and re-reads a cut ending with the next seed.

urdido should let a script line carry a `direction` passed to the service that takes
one, read and time each sentence as its own take, and place takes with a declared breath
between them, so the edit can cut on any sentence.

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
