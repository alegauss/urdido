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

### §UR120 What the voice reads apart from what is checked

Found in Jogarei (JO388), 2026-12-04. Jogarei TV keeps a dictionary of how the voice
must say a word it gets wrong ("Steam" -> "Stím") and, per line, a `say` spelling ("91%"
-> "noventa e um por cento"). It sent urdido the respelled text
(site/src/lib/tv-urdido.js, `spokenWith`), so the first test program came back
`needs_review` on all four takes for `missing ["noventa",...,"stím"]` / `extra
["91","steam"]`, burying two real mishearings.

Validated 2026-12-13: most of that is not urdido's. `pronounce` already respells what is
sent (narration.py `spoken`, used by `said`), the hearing takes the sound as the written
word (heard.py `compare`), and `canon` reads "91%" and "noventa e um por cento" alike.
Sent the written text with its dictionary in `pronounce`, Jogarei loses those alarms
with no change here.

What is left: `spoken` swaps whole words with `\b...\b`, so a key ending in a symbol
(`91%`) never matches, and a line whose spoken form is not a word swap has no way to be
sent apart from its text.

Do: match a `pronounce` key on whitespace or text edges rather than `\b`, and let a line
carry `say` (`{"pt": "Tem 91% no Steam", "say": {"pt": "..."}}`), sent instead of its
text while the hearing, captions and record keep the written one. Tests: a symbol key, a
`say` line heard clean, a stale take when `say` changes.

### §UR121 Narration with its own line names and no picture

Found in Jogarei (JO388), 2026-12-04, via `urdido prepare` on VoiceStudio. A TV program
is voice only: an opening, a run of host lines  and a close, read by two voices.

Two things the narration script cannot say:

- **Line names.** A script names its lines only as `intro`, `chapters.<n>.card`,
  `chapters.<n>.result` and `outro` (narration.py, `Takes.__init__`). Jogarei maps its
  lines onto that (site/src/lib/tv-urdido.js, `lineNames`): first = intro, last = outro,
  the rest paired as card/result, and a program whose middle count is odd is refused
  rather than padded. A duel's `pitch:<p>:1:2` becomes `chapter-1-result`, so a refusal
  or a review page names a line the owner never wrote.
- **A declaration with no picture.** `prepare` builds the whole declaration first, so a
  narration-only one still needs `[source] kind = "explainer"` and a shots file holding
  `{"title": ..., "segments": []}`; with `[]` it died with a traceback (`'list' object has
  no attribute 'get'` in pointing.py) and with `{"segments": []}` it was refused for the
  missing title. Jogarei writes both as filler (site/scripts/tv-urdido.mjs).

Do: a script may declare `lines` as an ordered map of its own names (`{"opening": {...},
"pitch-1-1": {...}}`) beside or instead of intro/chapters/outro, and every refusal,
review and take file uses those names; and `prepare` accepts a declaration with only
`[video]` and `[narration]` (no `[source]`), checking only what narration reads. A shots
file of the wrong shape is a refusal, never a traceback: `check_side_files` runs
`pointing.problems` on a file that failed its shape (validated 2026-12-13); skip it.

### §UR122 The close measured where the voice stops

Found in Jogarei (JO388), 2026-12-04, trying to retire Jogarei's own ending check
(site/src/lib/tv-endings.js) for urdido's (UR95). The same 676 sentence endings of the
TV's 524 clips, measured two ways:

- Jogarei's tv-endings.js: 3 cut, all Tuki "ends level".
- `urdido.prosody.check(line, words, file, {"max_fall": -2.5})` with each word timed by
  the clip's caption cues: 62 cut in 46 lines. 52 are "it stops level" on sentences the
  owner hears falling. Several report a close of exactly 0 semitones. Six are "cut short".
  One is a falling question.

Why they differ: urdido tracks pitch between the first word's start and the last word's
end (`track(pcm, start, end)`) and takes the last 0.3 s of that span. tv-endings takes
the last 0.3 s of *voice*, found where the samples stop (`voiceEnd`), which a word's end
does not mark. urdido also reads at 8 kHz (`RATE = 8000`).

Also: an exclamation is held to the fall too. The owner ruled (2026-12-01) that an
exclamation may close level or up by design ("nem dá dois reais!", laughing), and
tv-endings exempts a sentence ending in "!".

Do: measure the close over the last `CLOSE` seconds before `voice_end` (as the pace
already does), refuse to report a fall from too few voiced frames instead of 0, and skip
the fall for a sentence ending in "!". Done when those 676 endings give tv-endings' 3
(the list is in Jogarei's `tv-voice.mjs --audit`), so Jogarei can drop tv-endings.js.

### §UR123 The rendered timeline carries footage sound and sound effects

Found while taking up Jogarei's JO389 (2026-12-06): moving Jogarei TV's programs from
`site/scripts/tv-video.mjs` to `urdido build` with the `rendered` kind (UR98).

The TV's picture is a page stepped by a clock, and its sound is more than a narration
over one bed. Today tv-video.mjs mixes, on the page's timeline:

- each trailer's own sound under its span, except where a song was claimed on YouTube,
  where the span plays silent and the bed carries it;
- a one-shot sound (the stinger hit) at given seconds;
- a music bed chosen per program mood, ducked under the voice;
- two speakers (the presenter and a cohost), each line its own file.

`rendered.composite` lays footage with `-an`, the timeline has no place for a sound
effect or a second bed, and `mixed` takes one bed. So the TV cannot move: its trailers
would go silent.

Validated 2026-12-13: `rendered` and `explainer` mix through `explainer.mixed`, which
takes only the takes and one bed and fixes -14 LUFS, ignoring `[audio]`;
`audio.mix.voice_track` already places a `Sound` (file, from, at, length, gain) and
reads `Loudness`, as scenes and chaptered do. Do: move both kinds onto `voice_track`; a
footage span's `sound` (on, gain, or off for a claimed song) and a timeline `sounds`
list become `Sound`s. One bed per declaration is enough.

Takes that urdido did not buy (UR121 is the voice-only half) are the second gap: the
TV's voices come from its own engine, with their word cues. That is its own line.

### §UR124 Takes urdido did not buy

Found while taking up Jogarei's JO389 (2026-12-06): moving Jogarei TV's programs from
`site/scripts/tv-video.mjs` to `urdido build` with the `rendered` kind (UR98).

`Rendered.rendered` reads takes only through `Takes`: a script line urdido knows and a
take file `urdido prepare` bought. Jogarei TV's voices are made by its own engine
(tv-voice.mjs: a VoxCPM2 clone per speaker, the presenter and the cohost), stored with
their text, duration and word cues in `.cache/tv/voz/` and listed in a voice manifest.
JO388 moves the reading and refusing of those voices to urdido and waits on UR122; until
then, and for any product with its own voice pipeline, the timeline cannot name a voice
file urdido did not buy.

Validated 2026-12-13: wider than the rendered kind. `Takes.current` holds a take only
with urdido's own `.prov.json`, so a narration a person recorded is refused by every
kind. Do, at `Takes`: a given take (file, text, speaker, word times when it has them),
declared per line, which every kind places, the mix, captions and finished-cut checks
treat like a bought one, and `urdido prepare` never buys again.

UR121 (voice-only programs naming lines freely) is the neighbouring half: it lets the TV
buy its voices through urdido later; this line lets it finish them before then.

### §UR125 Silent videos

Making fespsp-institucional's video/busca-ia (2026-12-08): a silent, one-minute walk
through a site's search, recorded by Playwright and built as `chaptered`. The owner
asked for no sound at all.

`[narration] script` and `takes` are required by `chaptered` and `rendered` alike, and
`Takes` reads `intro`, every `chapters.<n>.card` and `.result`, and `outro` from the
script. A silent video therefore declares a roteiro.json whose lines are all empty
strings and an empty `narracao/` folder, only so the build can find nothing in them. The
build then worked: chapter cues became chapter-title captions, and the output has no
audio stream. But nothing in the declaration says the video is meant to be silent, so a
forgotten take and a deliberate silence look the same to the checks.

What urdido should do: let a video declare itself silent (`[video] silent = true`, or
`[narration]` omitted for `chaptered` and `rendered`), with chapter titles read from the
recording's `chapters.json` or a small titles table. `check` then refuses a silent video
that declares takes, and a narrated one whose takes are missing, instead of treating
both as the same empty folder.

Validated 2026-12-13: chaptered reads `[narration]` unconditionally (chaptered.py
`Takes(...)`), and a silent rendered would die in the mix too: `explainer.mixed` builds
`amix=inputs=0`, which ffmpeg refuses. Comes after UR126, which sets each kind's needs.

### §UR126 What each kind needs, checked before the build

video/busca-ia in fespsp-institucional (2026-12-08), `urdido build video.toml --language
pt-BR --plan` on a `chaptered` declaration that `urdido check` passed.

The plan rasterised the nine cards and then died with a traceback, `KeyError:
'title_languages'`, at `pipelines/chaptered.py` line 107
(`self.decl["video"]["title_languages"]`). The reference (docs/specs/declaration.md)
lists `title_languages` under `[video]` with no default and not as required, and `check`
accepts a `[video]` without it. Worked around by declaring `title_languages = { "pt-BR"
= "por" }`, the same table as `languages`.

What urdido should do: default `title_languages` to `languages` when absent (what the
captions code already does when it is None), or make `check` require it for `chaptered`.
Either way a declaration that passes `check` never dies on a KeyError, the rule UR65 and
UR86 set for other tables.

Validated 2026-12-13: the same chaptered build indexes `[narration] script/takes`,
`[cards] declaration` and `[cards] words` too, while `check` requires only `[video]` at
the top and only `[source]` keys per kind (`KIND_NEEDS`). This is the third one-key fix.
Do it once: extend `KIND_NEEDS` to the tables and keys each kind's build reads, default
`title_languages` to `languages`, and test that a minimal declaration of each kind that
passes `check` runs `--plan` without a KeyError.

### §UR127 Declarable card lengths and a length budget

video/busca-ia in fespsp-institucional (2026-12-08): a silent `chaptered` cut that had
to fit in one minute.

The cards' lengths are fixed in code: `ClipVideo.card_seconds` 2.5,
`FullVideo.title_seconds` 3 and `final_seconds` 6, so the opening, four chapter cards
and the closing card cost about 21 s of a 57 s video, and the closing card alone holds
for 8.5 s (its title card, then held again). None of it is in the declaration, so the
only lever left was the recording: I re-recorded three times, trimming pauses in the
product, and checked `total` in the plan JSON by hand after each.

What urdido should do: declare the card lengths (`[cards] seconds`, `closing`, or
per-card) and a length budget (`[video] max_seconds = 60`) that `--plan` checks,
refusing with how many seconds over and which pieces are longest, so fitting a cut to a
limit is one plan and not a loop of re-records.

Validated 2026-12-13: the fixed lengths are three sets, `ClipVideo.card_seconds`
(assemble/clip.py), the scenes assembler's own `card_seconds` (assemble/scenes.py) and
`FullVideo.title_seconds`/`final_seconds` (assemble/video.py); the declared lengths
reach all three, and the budget reads every kind's plan `total`.

### §UR128 Documented card theme and chapters contract

video/busca-ia in fespsp-institucional (2026-12-08), the first `chaptered` video outside
the Dumont demo.

`[cards] declaration` must hold a theme with `fonts.dir/display.files/text.file`, nine
`colors`, `background`, `glow.{color,landscape,portrait}` and
`ridges.{far,near,height,drift}` with SVG polygon points, and a words table with `what`,
`brand`, `line`, `chapter`, `store`, `tryIt`, `tryTitle` and `tryLinks` (icons limited
to store, docs, code). None of it is in docs/specs/declaration.md or the site's guides;
I learned the shape from `cards/html.py` and the fixture in `tests/fonts.py`. Likewise
the `chapters.json` a `chaptered` recording must leave (record, language, chapters with
numbered titles, start/end, skip from/to, focus at/box x,y,width,height) is documented
only in the docstring of `sources/recording.py`.

Validated 2026-12-13, and wider: `--reference` documents only video.toml, though the
script, cards, shots, storyboard, highlights and claims schemas already sit in
declaration.py; `CARDS` holds `words` and `colors` as any value, so neither `check` nor
a reference can name their keys; and chapters.json has no schema at all.

What urdido should do: generate a side-file reference from those schemas, give `words`
and `colors` a shape, add a chapters.json schema `check` reads, and ship a starter
(`urdido init --kind chaptered`, or an example under examples/) with a neutral theme a
brand edits, so a new video starts from a file that builds.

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
