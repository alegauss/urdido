# Improvements

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

### Â§UR47 The side files and values checked

UR23 gave video.toml a key schema (`urdido.declaration.SCHEMA`). UR56 typed its values
(NUMBER, TEXT, FLAG, LIST), and the steps since check every side file the declaration
names against its own shape with the same did-you-mean refusal: the narration script,
the storyboard, the cards, the highlights, the claims and the translation tables
(`side_files`, `check_side_files`, run by `urdido check` and by `Project` before any
work).

What is left: the defaults still live at each `.get(key, default)` in the modules, so
the reference and the JSON Schema cannot say what an absent key means. Give each table a
dataclass holding its types and its defaults, load the declaration into them once in
`Project`, and let `reference()` and `json_schema()` read the dataclasses rather than
the key table.

Done when no module reads a default that the model does not hold, and
docs/specs/declaration.md names each key's default.

## Block C — Adoption in marketing (video-maker replaced by urdido)

## Block D — Inherited from video-maker (marketing Block B)

### §UR136 Stale prepare lock after a killed run

From jogarei, 2026-12-15. `site/scripts/tv-voice.mjs` runs `urdido prepare --service
voicestudio` once per TV line. I stopped that run while it was in the middle of a line.
The child prepare died after it had taken `.polyweave/prepare/EXECUTING.lock`
(prepare.py, `os.open(lock, O_CREAT | O_EXCL)`), so the lock was never released.

Every later `urdido prepare` in that repo then failed with `FileExistsError: [Errno 17]
File exists: ...EXECUTING.lock`, shown to the caller as a raw Python traceback. Six runs
in a row failed before anyone looked. The file was empty, with no pid and no time in it,
and no urdido process was alive. I checked the process list and deleted the lock by
hand.

What urdido should do instead:

- Write the owner's pid and start time into the lock.
- On a later run, treat a lock whose pid is gone as stale: take it over and say so in the report.
- When the lock is live, refuse in plain words (who holds it, since when) rather than with a traceback.
- Release the lock on SIGTERM and SIGINT as well as on a normal exit.

A paid service needs this most, since the lock guards against buying twice. VoiceStudio
is free, so there a stale lock only blocks the run.

## Block E — The site (urdido's front door for a product manager)
