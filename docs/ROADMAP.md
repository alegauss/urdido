# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR133** (deps: —) (from: jogarei) **urdido words' hint for a given take outside the takes folder names its folder as the language, so the command fails** — A program of dozens of given lines fills the build log with a wrong command each. → §UR133
- 📋 **UR134** (deps: —) (from: jogarei) **A QA refusal with a known remedy (strong flash, true peak) stops the build with a traceback and names no setting** — The consumer digs the reason out of a stack, and never learns of the [qa] settings. → §UR134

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
