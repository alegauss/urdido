# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR121** (deps: UR126) **A narration script names lines only intro, chapter-N and outro, and prepare needs a shots file even for voice alone** — A voice-only program (Jogarei TV) has to rename its lines and fake a picture to be read, and refusals name lines nobody wrote. → §UR121
- ⏳ **UR122** (deps: —) **urdido's closing fall flags 52 of 676 TV sentence endings as level where Jogarei's own check flags 3** — Tuki's TV closes give 15 level to tv-endings' 3: urdido measures inner sentences and a coarser 8 kHz track. → §UR122
- 📋 **UR123** (deps: —) (from: jogarei) **A rendered picture's footage plays silent and its timeline cannot place a sound effect** — Jogarei TV cannot move its programs to urdido build: its trailers would lose their own sound and the stinger hit. → §UR123
- 📋 **UR124** (deps: —) (from: jogarei) **Only takes urdido bought can be placed, so a voice recorded by hand or by another engine cannot narrate** — Jogarei TV makes its voices with its own clones and cues; until urdido takes them as given files, its programs stay on their own mix. → §UR124
- 📋 **UR125** (deps: UR126) (from: FESPSP Institucional) **A silent video cannot be declared: chaptered and rendered require a narration script and takes folder** — A video meant to have no voice must fake an empty script and folder, and the checks cannot tell a deliberate silence from a missing take. → §UR125
- 📋 **UR126** (deps: —) (from: FESPSP Institucional) **check passes a declaration missing a table or key its kind's build reads (title_languages, [narration], [cards] words)** — Third one-key fix after UR65 and UR86: a declaration that passed check still costs a traceback and a read of the pipeline's code. → §UR126
- 📋 **UR127** (deps: —) (from: FESPSP Institucional) **Card lengths are fixed in code: a 57 s cut spends 21 s on cards and 8.5 s on the closing card, none declarable** — Fitting a cut to a one-minute limit means re-recording the product until the plan total fits, instead of shortening a card. → §UR127
- 📋 **UR128** (deps: —) (from: FESPSP Institucional) **The cards theme and a chaptered recording's chapters.json are documented only in the code and a test fixture** — The first chaptered video outside the demo cost an afternoon reading cards/html.py and tests/fonts.py to learn the theme and marks. → §UR128

## Block E — The site (urdido's front door for a product manager)

## Done when — UR19

- **0.1.0 installs from PyPI and urdido build --help answers** In a fresh virtualenv,
  pip install urdido==0.1.0 succeeds and urdido build --help prints its usage, which
  needs the trusted publishers registered and the build command in the wheel.

## Done when — UR30

- **urdido-record installs from the npm registry by name** npm install urdido-record in
  a fresh folder brings the helpers at the Python package's version, and an import of
  urdido-record/terminal-replay resolves.

## Done when — UR4

- **The Japode videos build with urdido and drop their bin scripts** japode/scion and
  japode/docker each build from a video.toml with urdido build, their bin/build.py and
  short.py are gone, and the published cuts come out the same.

## Done when — UR43

- **No baseline is left in pyproject.toml** pyproject.toml has neither per-file ignores
  nor format exclusions, and ruff check and ruff format --check pass on the whole tree.

## Done when — UR77

- **An auto shot starts past the trailer's lead-in, and credits refuse at --plan**
  tests/test_window.py: a clip opening on 2 s black and 2 s still starts near 4 s, the
  plan names the measured second, and a shot with no [source] sources credit stops
  --plan.
- **A program of store trailers is fetched and credited from its URLs** Ten store
  trailer URLs become library assets with origin, date and credit, and explainer shots
  name them; reusing a trailer without a reuse licence is a person's decision first.

## Done when — UR122

- **Tuki's TV endings flagged by urdido match tv-endings' audit** Run Jogarei's
  tv-voice.mjs --audit and urdido's prosody.check over the same read lines (words from
  the manifest's cues): Tuki's level closes agree within one, so Jogarei can drop
  tv-endings.js.

## Non-goals
