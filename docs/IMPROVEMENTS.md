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

### §UR113 Seed and instruction for a VoiceStudio voice

Found while moving Jogarei TV's voices onto `urdido prepare` (Jogarei JO388). The TV's
two hosts are VoiceStudio clones on VoxCPM2, each read with its own fixed seed, and
lines holding a question or a delivery direction are read with VoxCPM2's `--instruct`
(`site/scripts/tv-voice.mjs`). A take cut short inside its last word is read again with
the next seed.

urdido's narration script reaches VoiceStudio through polyweave's `voice.lines`, which
sends neither a seed nor an instruction (polyweave PW737). Once that lands, urdido still
has nothing to send: a voice in the declaration names a profile and a model but no seed,
and the per-line direction UR83 added is not known to reach this service as an
instruction, nor is a question given its own instruction.

What urdido should do, after PW737: let a declared voice carry a `seed`; pass each
line's direction (and a voice's question instruction, where it declares one) to
`voice.lines` as `instruct`; when a take is refused as cut (UR95) and bought again, step
the seed rather than repeat it, recording the seed that passed in the take record so the
voice page (UR91) and the ledger (UR90) show it.

### §UR114 Fonts outside the declaration's folder

Jogarei TV's Shorts (JO385) are cut by `urdido shorts` from a declaration that
`site/scripts/tv-video.mjs --shorts` writes beside each program's MP4, in
`.cache/tv/video/<program>/`. The channel's font, a static TTF of Bricolage Grotesque,
lives once in the repo at `site/scripts/fonts/`. Declaring `[shorts.look] fonts =
"D:\...\site\scripts\fonts"` (absolute) failed every Short with only `'D:\...\fonts' is
not in the subpath of '<declaration folder>'`: `safe_area` calls
`fonts.relative_to(root)` to hand the provider a relative path, so a folder outside the
declaration's own is a bare `ValueError` with no remedy, though the ffmpeg burn itself
reads an absolute `fontsdir` fine.

Workaround in Jogarei: tv-video.mjs copies the TTF into `<out>/fonts/` before every cut
and declares `fonts = "fonts"`.

urdido should accept a fonts folder anywhere: resolve it, and give the provider an
absolute path (or the path relative to whatever root it can use), or refuse at
`declared()` with a sentence naming the key and what it takes.

### §UR115 A cut names its own files

Jogarei TV cuts one Short per game of a program (JO385, `site/scripts/tv-video.mjs
--shorts`), and the channel's uploader (`tv-upload.mjs --shorts`) and its records key
each Short by `<nn>-<game id>` (`01-automobilista.mp4`, `.txt`, `.upload.json`).
urdido's `[shorts] out` is formatted with `n` and `language` only, so one declaration of
ten cuts can name its files by number and nothing else.

Workaround in Jogarei: the declaration says `out = "shorts/{n:02d}"`, and tv-video.mjs
renames each `NN.mp4` to its `NN-<id>.mp4` after urdido finishes, deleting urdido's
`NN.txt` and writing the channel's own youtube text in its place.

urdido should let a `[[shorts.cut]]` carry its own name (say `name = "automobilista"`,
usable as `{name}` in `out`), so the files urdido writes are the ones the channel keeps
and a rerun never leaves a numbered copy beside a renamed one.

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
