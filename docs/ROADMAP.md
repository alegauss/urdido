# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR75** (deps: polyweave: PW729) (from: polyweave) **Narration can only be bought from ElevenLabs, so a free local voice from VoiceStudio cannot narrate a video** — Every take and retake costs credits, and the credit line the video publishes would be false for a local voice. → §UR75
- 🛠 **UR83** (deps: UR80 ✅) (from: jogarei) **A script line takes no delivery direction and a sentence cannot be bought as its own take, so a host sounds flat** — Left: prepare buying a by_sentence line's sentence takes, retaking one alone, and joining them into the line's take. → §UR83
- 📋 **UR84** (deps: —) (from: jogarei) **A moment inside a shot's footage cannot be pinned to a narration word, so its start second is computed by hand** — Jogarei's race gag needed the countdown's GO frame on the word 'acelera', and every retake moved the words and redid the sum by hand. → §UR84
- 📋 **UR85** (deps: —) **An end screen card's second is typed by hand, though urdido retention already names where viewers drop** — A card belongs just before a drop, and copying seconds from the retention report into [endscreen] goes stale when the cut changes. → §UR85
- 📋 **UR86** (deps: —) **A cards declaration with no words table passes check, and a scenes or illustrated build dies on KeyError 'words'** — UR65 checks languages only where words exist, so a theme-only cards file still reaches the build's bare lookup. → §UR86
- 📋 **UR87** (deps: —) (from: jogarei) **Takes are placed by transcript word times, so two can overlap on the timeline and nothing refuses it** — Jogarei's vertical Radar played two of Tuki's sentences on top of each other, because Whisper compressed the times of a spoken price. → §UR87
- 📋 **UR88** (deps: —) (from: jogarei) **A heard take is compared with the script word for word, so spoken numbers raise false alarms and misread names pass** — Jogarei's Radar spent takes on F25 and XIX heard as digits while Domem for Dolmen and a wrong price phrase went unflagged. → §UR88
- 📋 **UR89** (deps: —) (from: jogarei) **A take that reads flat, rushed or with a falling question passes every check, and only a person listening finds it** — Jogarei's owner judged Tuki's reads by ear as lifeless, and each verdict cost a listening pass and a new round of takes. → §UR89
- 📋 **UR90** (deps: UR75, UR83 🛠, UR88, UR89) (from: jogarei) **Each sentence keeps its first passing take, and a better one is found only by changing the seed by hand** — Jogarei's Radar re-read a price sentence twice by hand before a take said it right; scored takes and a ledger would choose and remember. → §UR90
- 📋 **UR91** (deps: UR87, UR88, UR90) (from: jogarei) **The voice of a cut can be reviewed only by opening each take's transcript, the logs and frames pulled one by one** — Jogarei's Radar review rebuilt the same state from scattered files every round, and the owner had no single page to judge the voice. → §UR91
- 📋 **UR92** (deps: UR84) (from: jogarei) **A sentence that points at the picture, like olha or look, passes check with no footage pinned to its word** — Jogarei's Radar said olha o tamanho desse bicho three seconds before the monster appeared, and only the owner watching caught it. → §UR92
- 📋 **UR93** (deps: UR84) (from: jogarei) **Nothing finds where a named thing appears in a footage file, so a pin's second is read off a contact sheet by eye** — Jogarei's Radar found the Dolmen monster at 41.5 s by looking at frames, a second that goes stale when the store replaces the trailer. → §UR93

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

## Done when — UR83

- **A line's direction and delivery reach its voice, and changing one is a retake**
  tests/test_direction.py: a line's delivery overrides its speaker's, its direction
  leads the text the voice is given, a changed direction leaves the take stale, and
  prepare buys it in its own group.
- **A block is bought one sentence at a time, placed with a breath** A Radar de Ofertas
  block of four sentences is four takes, each retaken alone, placed with the declared
  breath between them, and a game cut lands on the sentence naming it.

## Non-goals
