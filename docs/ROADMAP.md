# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- ⏳ **UR75** (deps: polyweave: PW729) (from: polyweave) **Narration can only be bought from ElevenLabs, so a free local voice from VoiceStudio cannot narrate a video** — Left: the credit line written from each take's recorded service, and a non-commercial take refused on a commercial channel. → §UR75
- 📋 **UR90** (deps: UR75 ⏳, UR83 ✅, UR88 ✅, UR89 ✅, UR95) (from: jogarei) **Each sentence keeps its first passing take, and a better one is found only by changing the seed by hand** — Jogarei's Radar re-read a price sentence twice before a take said it right; scored takes and a ledger would choose. → §UR90
- 📋 **UR91** (deps: UR87 ✅, UR88 ✅, UR90) (from: jogarei) **The voice of a cut can be reviewed only by opening each take's transcript, the logs and frames pulled one by one** — Jogarei's Radar review rebuilt the same state from scattered files every round, and the owner had no single page to judge the voice. → §UR91
- 📋 **UR94** (deps: —) (from: jogarei) **urdido upload sends only a cut it built, once, and cannot schedule, read back, retitle or retire a video** — Jogarei TV keeps a 579-line uploader of its own because a running channel needs these after the first upload. → §UR94
- 📋 **UR95** (deps: —) (from: jogarei) **A take whose last word is cut short or whose closing statement does not fall passes hearing and prosody** — Jogarei TV put fourteen sentences on air ending cut while Whisper heard them all as whole. → §UR95
- 📋 **UR96** (deps: UR93 ✅) (from: jogarei) **A footage clip's closing card is not indexed, so a loop or a cut that runs to its end plays the card** — urdido's own footage loop replays a short clip's end card, and Jogarei TV confirms every trailer's card by eye. → §UR96
- 📋 **UR97** (deps: UR95, UR96) (from: jogarei) **urdido's finished-cut checks run only on cuts it built, so a video rendered elsewhere is reviewed by watching it whole** — Jogarei TV's owner found a repeated end card and two cut sentences only by watching; urdido had checks for both. → §UR97
- 📋 **UR98** (deps: —) (from: jogarei) **A picture rendered outside urdido cannot be finished by it, so its mix, mastering and captions are copied by hand** — Jogarei TV's 711-line page renderer redoes urdido's finishing; output from Remotion or Blender meets the same wall. → §UR98
- 💭 **UR108** (deps: —) **A vertical crop can cut a shot's on-screen text in half and nothing says so before the cut is watched** — Blood Knot's menu was cropped through its text in Jogarei's vertical Radar, and only the owner's eye caught it. → §UR108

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

## Done when — UR75

- **The credit line names the service each take recorded** A description built from
  VoiceStudio takes credits VoiceStudio and its engine, not ElevenLabs; a declared
  generated line still wins.
- **A non-commercial take is refused on a commercial channel** A take whose record says
  commercial false (OmniVoice's CC-BY-NC) stops the build of a video the declaration
  marks commercial, naming the take and its licence.

## Non-goals
