# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR156** (deps: —) (from: jogarei) **A refused take stays refused after the lexicon changes, though a take already on disk would pass** — Only a line bought in the run is scored again, so the fix costs a new read by hand and minutes of GPU each time. → §UR156
- 📋 **UR157** (deps: —) (from: jogarei) **A refused name says it was not heard, never what was heard in its place** — A voice that says a name wrong and a transcriber that spells it another way read the same, and each wants a different fix. → §UR157
- 📋 **UR158** (deps: —) (from: jogarei) **Choosing how a voice should be told to say a name means a throwaway script or a guess** — A wrong guess in pronounce re-reads every line that says the name, and nothing shows which spelling the voice reads right. → §UR158
- 📋 **UR159** (deps: —) (from: jogarei) **A line refused for the same name take after take keeps buying new seeds** — A new seed seldom mends a name the script spells badly, so the time goes to takes that fail for the reason already known. → §UR159
- 📋 **UR160** (deps: —) (from: jogarei) **urdido prepare ends in a raw traceback when polyweave.toml is in a parent folder of the video's and --root is not given** — Whoever makes the video has to read Python frames to learn that one option was missing. → §UR160
- 📋 **UR161** (deps: —) (from: jogarei) **A rendered video cannot have captions drawn in the picture, so a cut watched without sound needs its own renderer** — The caption grouping is copied into each renderer and can disagree with the SRT after a retake. → §UR161

## Block E — The site (urdido's front door for a product manager)

## Non-goals
