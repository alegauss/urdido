# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR109** (deps: —) (from: jogarei) **A Short cut from an outside 16:9 video is cropped to the centred 4:3, cutting the source's edge graphics in every Short** — A TV program's lower third and channel mark sit at the edges, so a Short loses the game's name and the brand JO141 keeps. → §UR109
- 📋 **UR110** (deps: —) (from: jogarei) **A Short cannot carry its own pointer: one pointer per language serves every cut of a declaration** — Each TV Short ends on its own game's address, so one program needs eight declarations and eight runs. → §UR110
- 📋 **UR111** (deps: —) (from: jogarei) **urdido shorts refuses to cut anything when the provider has no vision model, though the crop-text check only advises** — A Short cannot be cut on a machine without a running ollama and a 6 GB model, for a check that is advice. → §UR111
- 📋 **UR112** (deps: —) (from: jogarei) **urdido upload --retire can only unlist or delete a replaced video, never make it private** — A claimed cut stays playable by its link when unlisted and loses its claim record when deleted, so Jogarei keeps its own YouTube call. → §UR112
- 📋 **UR113** (deps: polyweave: PW737) (from: jogarei) **A declared voice carries no seed and a line's direction never reaches VoiceStudio as an instruction** — A VoiceStudio host cannot read the same way twice or retake a cut word with the next seed, so Jogarei TV keeps its own voice loop. → §UR113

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
