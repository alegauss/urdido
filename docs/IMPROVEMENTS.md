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

### §UR137 Footage checks stop a voice-only prepare

Jogarei TV reads each host line alone: `tv-voice.mjs` writes a one-line explainer
declaration (script.json, a `shots.json` with `segments: []`, video.toml) and runs
`urdido prepare ... --execute` to buy the take. On 2026-12-15 the line "Segundo lugar, e
olha o tamanho disso: quase 800 mil avaliações..." was refused:

`urdido build: a side file is refused: shots.json: chapter-1 says 'olha' ... and no shot
pins a footage moment to a word of it; give a shot under it a moment and a word, or set
the script's pointing`

The check (UR92) protects a cut: a pointing word promises footage on screen as it is
said. A voice-only prepare builds no cut, and its shots file is empty only because UR121
made prepare need one, so the remedy (pin a shot) cannot apply and the take is never
bought.

Workaround in jogarei's `tv-voice.mjs` `readByUrdido`: the line's script carries
`pointing: { pt: [] }`, a setting written only to get past a check that does not apply.

What urdido should do: run the footage checks (pointing, and any other check about what
is on screen) when a cut is built, not when `prepare` plans voice for a declaration
whose shots hold no segments. `check` may still warn, naming the sentence.

### §UR138 The picture composite deadlocks and urdido waits on it forever

Jogarei TV, program `morreu-joga-de-novo` (624.5 s, 20 shots), run by `update-tv.cmd` as
`urdido build .cache/tv/video/morreu-joga-de-novo/work/urdido/video.toml --language
pt-BR` on 2026-12-23. The build printed "Sound and picture: urdido build" and nothing
else for over an hour.

What was going on: the ffmpeg that `composite()` in `pipelines/rendered.py` builds opens
the same `base.mkv` 20 times, each with its own `-ss/-t`, and chains 20
`overlay=eof_action=pass:enable=between(...)` filters, each input shifted with
`setpts=...+start/TB`. It wrote 20 MB of `parts/rendered/picture.mp4` in the first 23 s
(15:27:19 to 15:27:42). After that the file stayed the same size, and the process sat at
0 CPU with 3.3 GB resident and 416 threads all waiting. Likely cause: every input
decodes from t=0 but its overlay takes frames only from its `start`, so frames queue
until ffmpeg deadlocks. The owner could not tell a slow build from a stuck one. Someone
had to find the PID, measure its CPU by hand, compare the output file's mtime and kill
the process.

What urdido should do instead:
- Never wait on ffmpeg forever. Watch the output size or `-progress`, and after N seconds with no progress, kill the process and refuse with the step, the file and the last time reached.
- Print progress during long steps (time reached / length) so a stall shows.
- Build the picture so that this many shots cannot deadlock. For example, cut each shot to its own segment and concat them, or use one input with `trim`, instead of N seeking inputs plus N timed overlays.

## Block E — The site (urdido's front door for a product manager)
