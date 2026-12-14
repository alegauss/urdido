# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

- 📋 **UR34** (deps: polyweave: PW741) **Polyweave shipped PW712 to PW716 whole, so it composes cuts beside urdido and no check says which primitive it uses** — Two products keep the same preflight, catalogue and claims, so a fix lands in one and the other drifts. → §UR34

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR77** (deps: —) **A third-party trailer must be downloaded and trimmed by hand, and nothing finds where its real footage starts** — Left: explainer shots naming a library asset, a local trailer recorded with its origin URL, credit and date; urdido never downloads one. → §UR77
- 📋 **UR122** (deps: —) **urdido's closing fall flags 52 of 676 TV sentence endings as level where Jogarei's own check flags 3** — Left: a 16 kHz, 10 ms pitch track through a numpy extra, the 8 kHz track kept without it, so urdido and Jogarei agree on Tuki's endings. → §UR122

## Block E — The site (urdido's front door for a product manager)

- ⏳ **UR100** (deps: UR99 ✅) **The site cannot show a video urdido built, so its one claim stays a claim** — Once the owner approves the cut, upload it as a release asset and wire the hero: video beside its video.toml, poster, three measured facts. → §UR100

## Done when — UR30

- **urdido-record installs from the npm registry by name** npm install urdido-record in
  a fresh folder brings the helpers at the Python package's version, and an import of
  urdido-record/terminal-replay resolves.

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

## Done when — UR100

- **The hero plays the approved short beside its video.toml** The owner approved the
  cut; it is a release asset, never in git; the site's hero plays it muted with captions
  beside its declaration, with a poster frame for the prerendered page and three
  measured facts (length, takes, languages) under it.

## Non-goals
