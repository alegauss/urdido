# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR75** (deps: polyweave: PW729) (from: polyweave) **Narration can only be bought from ElevenLabs, so a free local voice from VoiceStudio cannot narrate a video** — Every take and retake costs credits, and the credit line the video publishes would be false for a local voice. → §UR75
- ⏳ **UR78** (deps: UR80 ⏳) **No character can present a video: nothing on screen moves its mouth or changes pose with the narration** — Left: poses by a script cue or a rule, and one presenter per speaker hidden on lines it does not read (after UR80). → §UR78
- ⏳ **UR80** (deps: —) **A video read by two narrators cannot be declared: a script has one voice, so a two-host duel is read outside urdido** — Left: captions that tell the speakers apart, by a name or a colour each speaker declares. → §UR80
- 📋 **UR81** (deps: —) **A series of videos of one structure needs a hand-written storyboard each, so a data-driven show is built elsewhere** — Jogarei TV adds one program a day from a JSON file of games; fifty storyboards by hand is why it has its own renderer. → §UR81
- 📋 **UR82** (deps: —) (from: jogarei) **A card cannot show a claim's value (a price, a figure) at the word that says it, nor be refused when the two disagree** — Jogarei's sale shorts drew every price card as hand-placed ASS events, and nothing caught a stale date or a card that disagreed with the voice. → §UR82
- 📋 **UR83** (deps: UR80 ⏳) (from: jogarei) **A script line takes no delivery direction and a sentence cannot be bought as its own take, so a host sounds flat** — Jogarei's Radar de Ofertas host sounded like he was reading, and its game cuts fell out of sync with the sentence naming the game. → §UR83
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

## Done when — UR77

- **An auto shot starts past the trailer's lead-in, and credits refuse at --plan**
  tests/test_window.py: a clip opening on 2 s black and 2 s still starts near 4 s, the
  plan names the measured second, and a shot with no [source] sources credit stops
  --plan.
- **A program of store trailers is fetched and credited from its URLs** Ten store
  trailer URLs become library assets with origin, date and credit, and explainer shots
  name them; reusing a trailer without a reuse licence is a person's decision first.

## Done when — UR78

- **A sprite presenter's mouth follows the narration's loudness**
  tests/test_presenter.py: the mouth is closed, half or open by each window's level and
  closed between lines, a missing mouth sprite is refused, and the overlay keeps the
  picture's size and length.
- **Poses follow the script, and each speaker has a presenter of their own** A script
  cue (or a card entering) changes the pose, and in a two-host video each presenter
  shows only while its speaker reads, which needs UR80's speaker per line.

## Done when — UR80

- **Each speaker's lines are bought and held current in its own voice**
  tests/test_speakers.py: read_by naming an unknown line or speaker is refused, a take
  is current only in its speaker's voice, and prepare asks voice.lines once per speaker,
  plan and purchase.
- **Captions tell the speakers apart** A speaker's declared name (or colour) marks its
  lines in the SRT, VTT and burned captions of a two-host video, and a one-voice
  script's captions stay as they are.

## Non-goals
