# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR75** (deps: polyweave: PW729) (from: polyweave) **Narration can only be bought from ElevenLabs, so a free local voice from VoiceStudio cannot narrate a video** — Every take and retake costs credits, and the credit line the video publishes would be false for a local voice. → §UR75
- 🛠 **UR83** (deps: UR80 ✅) (from: jogarei) **A script line takes no delivery direction and a sentence cannot be bought as its own take, so a host sounds flat** — Left: prepare buying a by_sentence line's sentence takes, retaking one alone, and joining them into the line's take. → §UR83
- 📋 **UR90** (deps: UR75, UR83 🛠, UR88 ✅, UR89 ✅) (from: jogarei) **Each sentence keeps its first passing take, and a better one is found only by changing the seed by hand** — Jogarei's Radar re-read a price sentence twice before a take said it right; scored takes and a ledger would choose and remember. → §UR90
- 📋 **UR91** (deps: UR87 ✅, UR88 ✅, UR90) (from: jogarei) **The voice of a cut can be reviewed only by opening each take's transcript, the logs and frames pulled one by one** — Jogarei's Radar review rebuilt the same state from scattered files every round, and the owner had no single page to judge the voice. → §UR91
- 🛠 **UR93** (deps: UR84 ✅, polyweave: PW734) (from: jogarei) **Nothing finds where a named thing appears in a footage file, so a pin's second is read off a contact sheet by eye** — Left: a key frame and a description per shot from a vision model, and a pin that names what it wants instead of a second. → §UR93
- 📋 **UR94** (deps: —) (from: jogarei) **urdido upload sends only a cut it built, once, and cannot schedule, read back, retitle or retire a video** — Jogarei TV keeps a 579-line uploader of its own because a running channel needs these after the first upload. → §UR94
- 📋 **UR95** (deps: —) (from: jogarei) **A take whose last word is cut short or whose closing statement does not fall passes hearing and prosody** — Jogarei TV put fourteen sentences on air ending cut while Whisper heard them all as whole. → §UR95
- 📋 **UR96** (deps: —) (from: jogarei) **The footage index cannot say where a trailer's end card begins, so a cut or a loop plays the card** — Jogarei TV measures and confirms every trailer's end card by eye because no index names it. → §UR96
- 📋 **UR97** (deps: —) (from: jogarei) **urdido's finished-cut checks run only on cuts it built, so a video rendered elsewhere is reviewed by watching it whole** — Jogarei TV's owner found a repeated end card and two cut sentences only by watching; urdido had checks for both. → §UR97
- 📋 **UR98** (deps: —) (from: jogarei) **A video whose picture is a web page stepped by a clock cannot be a urdido source** — Jogarei TV's 711-line renderer copies urdido's mix, mastering and captions by hand because its picture is a page. → §UR98

## Block E — The site (urdido's front door for a product manager)

- 📋 **UR99** (deps: —) **urdido has no site: nothing tells a visitor what it is or why to try it** — A site/ workspace after modelado's (Vite, React, the viglet design system, prerendered, on Pages at alegauss.com/urdido/) is the front door a README cannot be. → §UR99
- 📋 **UR100** (deps: UR99) **The site cannot show a video urdido built, so its one claim stays a claim** — A hero that plays a short cut urdido made, beside the video.toml it came from, proves in seconds that a text file becomes a finished video. → §UR100
- 📋 **UR101** (deps: UR99) **Nothing names, in a product team's words, the cost urdido removes: videos that go stale every release** — A problem-then-answer section (re-edit by hand vs. change a line and rebuild) is what makes a product manager read on instead of filing urdido as a developer toy. → §UR101
- 📋 **UR102** (deps: UR99) **A visitor cannot see how a video gets made, nor which kinds of video urdido makes** — A numbered journey (declare, check, narrate, build, publish) and the four source kinds told as use cases let a non-developer picture their own video. → §UR102
- 📋 **UR103** (deps: UR99) **The page never says why an urdido video can be trusted: what its checks refuse before anyone watches** — A section on the checks and the nothing-staged rule answers a manager's real fear, a wrong or fake-looking video going out under the product's name. → §UR103
- 📋 **UR104** (deps: UR99) **A convinced visitor has no next step: no install, no first video, no way to hand urdido to the team** — A closing call to action (pip install, the quickstart, the Claude skill, the source) turns interest into a first build the same afternoon. → §UR104
- 📋 **UR105** (deps: UR99) **A shared link to the site has no social card, no llms.txt and no consent or privacy page** — The og card, llms.txt, JSON-LD and the opt-in analytics with its privacy page, all as modelado has them, make the link travel well and keep the family's consent. → §UR105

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

## Done when — UR93

- **Each shot of the index has a key frame and a description** A pin can only be found
  by name once each shot says what it shows.
- **A shot's pin names what it wants and the plan shows the shot it chose** The second
  read off a contact sheet goes stale when the store replaces the trailer.

## Non-goals
