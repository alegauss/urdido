# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- ⏳ **UR3** (deps: marketing: VM28) **Published videos have no end screen or cards pointing to the next video on the subject** — Scenes and chaptered videos end on a card drawn to the last frame, so [endscreen] is refused for them until their closing leaves its seconds free. → §UR3
- 🛠 **UR4** (deps: UR2 ✅, UR33 ✅, UR36 ✅, UR53 ⏳) **The Japode explainer videos are built by scripts copied into each video, outside video-maker** — The Japode videos declare their styles, closing, mark and credits, build with urdido, drop their bin scripts and reproduce their published cuts. → §UR4
- ⏳ **UR5** (deps: UR21 ✅, marketing: VM32) **A second cut of a video, to test a new opening, means copying the whole video folder and its declaration** — The review records which variant was uploaded and which retention report it is compared against, once marketing's VM32 review exists. → §UR5
- 📋 **UR44** (deps: polyweave: PW720) **A retake moves the old take's files aside by hand because voice.lines cannot buy a current take again** — Moving files behind polyweave's back is a workaround that a crash mid-run can leave half done. → §UR44
- ⏳ **UR53** (deps: UR51 ✅, polyweave: PW721) **An explainer's page film and terminal session are recorded by scripts copied into each video** — The page film (find and highlight a quoted sentence) waits on polyweave capture.web; then Scion's bin scripts go. → §UR53
- 📋 **UR64** (deps: —) **A video's long cut and its Shorts take one build call each, and nothing says a Short is older than its scenes** — The Viglet Shio promo's Shorts stayed cut from scenes replaced on 2026-11-18 while its long cut was current. → §UR64
- 📋 **UR65** (deps: —) **urdido check passes a per-language table (cards, script, anchors) missing a declared language; build dies on a KeyError** — The Viglet Shio promo's English build crashed on cards.json after its scenes were filmed, though check had said it passes. → §UR65
- 📋 **UR66** (deps: —) **A take bought without word times passes check, and the build's refusal names a module instead of the command** — The Viglet Shio promo's English build stopped on 'run urdido.narration_words' after check passed and ten takes were bought. → §UR66
- 📋 **UR72** (deps: —) **A chaptered video has one recording folder for every language, so recording one language overwrites the other** — The Turing WordPress demo's English recording replaces the pt-BR story.webm, and the pt-BR cut was kept only by a copy made by hand. → §UR72
- 📋 **UR73** (deps: —) **Nothing reads Studio's content export, so a funnel review computes viewed share and its first broken link by hand** — Marketing's VM32 review of the Japode videos needed a scratch script to find that impressions are the first broken link. → §UR73
- 📋 **UR74** (deps: —) **The Resolve project export keeps dissolves only in clip metadata, so Resolve imports straight cuts** — The Turing WordPress demo's project holds 40 dissolves as metadata and no OTIO transition, so its Resolve import cannot show them. → §UR74
- 📋 **UR75** (deps: polyweave: PW729) (from: polyweave) **Narration can only be bought from ElevenLabs, so a free local voice from VoiceStudio cannot narrate a video** — Every take and retake costs credits, and the credit line the video publishes would be false for a local voice. → §UR75
- 📋 **UR76** (deps: —) (from: jogarei) **urdido shorts cannot cut Shorts from an MP4 another tool rendered, and its [shorts] keys are documented by name only** — An adopter with its own video pipeline rewrites the Shorts reframe and loses the bounds UR2 checks. → §UR76
- 📋 **UR77** (deps: —) **A third-party trailer must be downloaded and trimmed by hand, and nothing finds where its real footage starts** — A program of ten store trailers would need ten downloads, ten start seconds and ten credits written by hand. → §UR77
- 📋 **UR78** (deps: —) **No character can present a video: nothing on screen moves its mouth or changes pose with the narration** — Jogarei TV's capybara and toucan hosts are its identity, and without a presenter layer its videos cannot move to urdido. → §UR78
- 📋 **UR79** (deps: —) **A built video is uploaded to YouTube by hand or by each adopter's script, with its captions left behind** — Jogarei wrote its own uploader, quota queue and retry, and still sends no caption track: urdido already holds the SRT. → §UR79
- 📋 **UR80** (deps: —) **A video read by two narrators cannot be declared: a script has one voice, so a two-host duel is read outside urdido** — Jogarei TV's two hosts share programs and duels, and urdido's single voice keeps its whole voice pipeline outside the framework. → §UR80
- 📋 **UR81** (deps: —) **A series of videos of one structure needs a hand-written storyboard each, so a data-driven show is built elsewhere** — Jogarei TV adds one program a day from a JSON file of games; fifty storyboards by hand is why it has its own renderer. → §UR81
- 📋 **UR82** (deps: —) (from: jogarei) **A card cannot show a claim's value (a price, a figure) at the word that says it, nor be refused when the two disagree** — Jogarei's sale shorts drew every price card as hand-placed ASS events, and nothing caught a stale date or a card that disagreed with the voice. → §UR82
- 📋 **UR83** (deps: UR80) (from: jogarei) **A script line takes no delivery direction and a sentence cannot be bought as its own take, so a host sounds flat** — Jogarei's Radar de Ofertas host sounded like he was reading, and its game cuts fell out of sync with the sentence naming the game. → §UR83
- 📋 **UR84** (deps: —) (from: jogarei) **A moment inside a shot's footage cannot be pinned to a narration word, so its start second is computed by hand** — Jogarei's race gag needed the countdown's GO frame on the word 'acelera', and every retake moved the words and redid the sum by hand. → §UR84

## Done when — UR19

- **0.1.0 installs from PyPI and urdido build --help answers** In a fresh virtualenv,
  pip install urdido==0.1.0 succeeds and urdido build --help prints its usage, which
  needs the trusted publishers registered and the build command in the wheel.

## Done when — UR30

- **urdido-record installs from the npm registry by name** npm install urdido-record in
  a fresh folder brings the helpers at the Python package's version, and an import of
  urdido-record/terminal-replay resolves.

## Done when — UR5

- **The review names the uploaded variant and its retention report** A variant's review
  records which cut was uploaded and the retention report it is compared against, so two
  openings of one episode are judged side by side.

## Done when — UR4

- **The Japode videos build with urdido and drop their bin scripts** japode/scion and
  japode/docker each build from a video.toml with urdido build, their bin/build.py and
  short.py are gone, and the published cuts come out the same.

## Done when — UR43

- **No baseline is left in pyproject.toml** pyproject.toml has neither per-file ignores
  nor format exclusions, and ruff check and ruff format --check pass on the whole tree.

## Done when — UR53

- **Scion's page shots are filmed by a declared visit through capture.web.** urdido
  record on the Scion declaration makes footage/page/*.webm with no bin script.

## Done when — UR3

- **An explainer's end screen is declared, checked and planned**
  tests/test_endscreen.py: check refuses a closing hold shorter than the end screen, the
  closing words stop where it starts, and the build writes endscreen.json with each card
  before it.
- **A scenes or chaptered video leaves its end screen's seconds free** Its closing card
  ends [endscreen] seconds before the last frame, check stops refusing [endscreen] for
  that kind, and the build writes endscreen.json as the explainer does.

## Non-goals
