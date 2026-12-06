# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR120** (deps: —) **A take is checked against the text the voice read, so a respelled word for the voice reads as a misheard one** — Every respelling (Stím for Steam) is a false alarm that buries the real mishearings in the review. → §UR120
- 📋 **UR121** (deps: —) **A narration script names lines only intro, chapter-N and outro, and prepare needs a shots file even for voice alone** — A voice-only program (Jogarei TV) has to rename its lines and fake a picture to be read, and refusals name lines nobody wrote. → §UR121
- 📋 **UR122** (deps: —) **urdido's closing fall flags 52 of 676 TV sentence endings as level where Jogarei's own check flags 3** — Jogarei cannot retire its ending check (JO388) while urdido's would flood its review sheet with false findings. → §UR122
- 📋 **UR123** (deps: —) (from: jogarei) **A rendered picture's footage plays silent, and its timeline cannot place a sound effect or another bed** — Jogarei TV cannot move its programs to urdido build: its trailers would lose their own sound and the stinger hit. → §UR123
- 📋 **UR124** (deps: —) (from: jogarei) **A rendered timeline names only takes urdido bought, so voices made by a product's own engine cannot be placed** — Jogarei TV makes its voices with its own clones and cues; until urdido takes them as given files, its programs stay on their own mix. → §UR124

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

## Non-goals
