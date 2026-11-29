# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR75** (deps: polyweave: PW729) (from: polyweave) **Narration can only be bought from ElevenLabs, so a free local voice from VoiceStudio cannot narrate a video** — Every take and retake costs credits, and the credit line the video publishes would be false for a local voice. → §UR75
- ⏳ **UR76** (deps: —) (from: jogarei) **urdido shorts cannot cut Shorts from an MP4 another tool rendered, and its [shorts] keys are documented by name only** — Left: cutting Shorts from an outside video plus a word-timed transcript and declared segments, in place of plan, picture and mix. → §UR76
- 📋 **UR77** (deps: —) **A third-party trailer must be downloaded and trimmed by hand, and nothing finds where its real footage starts** — A program of ten store trailers would need ten downloads, ten start seconds and ten credits written by hand. → §UR77
- 📋 **UR78** (deps: —) **No character can present a video: nothing on screen moves its mouth or changes pose with the narration** — Jogarei TV's capybara and toucan hosts are its identity, and without a presenter layer its videos cannot move to urdido. → §UR78
- 📋 **UR79** (deps: —) **A built video is uploaded to YouTube by hand or by each adopter's script, with its captions left behind** — Jogarei wrote its own uploader, quota queue and retry, and still sends no caption track: urdido already holds the SRT. → §UR79
- 📋 **UR80** (deps: —) **A video read by two narrators cannot be declared: a script has one voice, so a two-host duel is read outside urdido** — Jogarei TV's two hosts share programs and duels, and urdido's single voice keeps its whole voice pipeline outside the framework. → §UR80
- 📋 **UR81** (deps: —) **A series of videos of one structure needs a hand-written storyboard each, so a data-driven show is built elsewhere** — Jogarei TV adds one program a day from a JSON file of games; fifty storyboards by hand is why it has its own renderer. → §UR81
- 📋 **UR82** (deps: —) (from: jogarei) **A card cannot show a claim's value (a price, a figure) at the word that says it, nor be refused when the two disagree** — Jogarei's sale shorts drew every price card as hand-placed ASS events, and nothing caught a stale date or a card that disagreed with the voice. → §UR82
- 📋 **UR83** (deps: UR80) (from: jogarei) **A script line takes no delivery direction and a sentence cannot be bought as its own take, so a host sounds flat** — Jogarei's Radar de Ofertas host sounded like he was reading, and its game cuts fell out of sync with the sentence naming the game. → §UR83
- 📋 **UR84** (deps: —) (from: jogarei) **A moment inside a shot's footage cannot be pinned to a narration word, so its start second is computed by hand** — Jogarei's race gag needed the countdown's GO frame on the word 'acelera', and every retake moved the words and redid the sum by hand. → §UR84
- 📋 **UR85** (deps: —) **An end screen card's second is typed by hand, though urdido retention already names where viewers drop** — A card belongs just before a drop, and copying seconds from the retention report into [endscreen] goes stale when the cut changes. → §UR85
- 📋 **UR86** (deps: —) **A cards declaration with no words table passes check, and a scenes or illustrated build dies on KeyError 'words'** — UR65 checks languages only where words exist, so a theme-only cards file still reaches the build's bare lookup. → §UR86
- 📋 **UR87** (deps: —) (from: jogarei) **Takes are placed by transcript word times, so two can overlap on the timeline and nothing refuses it** — Jogarei's vertical Radar played two of Tuki's sentences on top of each other, because Whisper compressed the times of a spoken price. → §UR87
- 📋 **UR88** (deps: —) (from: jogarei) **A heard take is compared with the script word for word, so spoken numbers raise false alarms and misread names pass** — Jogarei's Radar spent takes on F25 and XIX heard as digits while Domem for Dolmen and a wrong price phrase went unflagged. → §UR88
- 📋 **UR89** (deps: —) (from: jogarei) **A take that reads flat, rushed or with a falling question passes every check, and only a person listening finds it** — Jogarei's owner judged Tuki's reads by ear as lifeless, and each verdict cost a listening pass and a new round of takes. → §UR89
- 📋 **UR90** (deps: UR75, UR83, UR88, UR89) (from: jogarei) **Each sentence keeps its first passing take, and a better one is found only by changing the seed by hand** — Jogarei's Radar re-read a price sentence twice by hand before a take said it right; scored takes and a ledger would choose and remember. → §UR90
- 📋 **UR91** (deps: UR87, UR88, UR90) (from: jogarei) **The voice of a cut can be reviewed only by opening each take's transcript, the logs and frames pulled one by one** — Jogarei's Radar review rebuilt the same state from scattered files every round, and the owner had no single page to judge the voice. → §UR91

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

## Done when — UR76

- **Any MP4 is held to the Shorts bounds, and every [shorts] key is typed**
  tests/test_shorts_measure.py: --measure passes and refuses by the provider's measures
  with the declaration's rules, and check names a [shorts] value of the wrong shape.
- **An outside video and its transcript are cut into Shorts by urdido shorts** A Jogarei
  TV program MP4 with a word-timed transcript and declared segments gives one vertical
  Short per game, titled in the safe area, each held to the bounds.

## Non-goals
