# Roadmap (active backlog)

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

- 📋 **UR136** (deps: —) **A killed prepare leaves EXECUTING.lock behind and every later prepare fails with a raw FileExistsError traceback** — A stopped narration run blocks all later reads until someone finds and deletes an empty lock file by hand. → §UR136
- 📋 **UR137** (deps: —) **prepare refuses a voice-only line that says olha, asking to pin footage the declaration does not have** — A TV line with a pointing word cannot get its take, and the only way through is turning the check off in the script. → §UR137
- 📋 **UR138** (deps: —) **A rendered build hangs forever at Sound and picture when ffmpeg stalls on many shots: no progress, timeout or error** — The owner cannot tell a slow build from a dead one and loses an hour before killing ffmpeg by hand. → §UR138

## Block E — The site (urdido's front door for a product manager)

## Non-goals
