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

### §UR156 Takes on disk judged again when the rule changes

Jogarei TV, 2026-12-28: the opening of the Mewseum analysis was refused because the
transcriber wrote the name "Museum". The name's `lexicon` got `also: ["Museum",
"E-Museum"]` and the line was prepared again: same take, same refusal. In `prepare.py`
the best-of choice runs only for lines in `bought_now`, so a line with nothing bought is
never scored again, and the takes set aside beside it are never looked at. With the new
lexicon, 2 of the 14 word records on disk for that line had no refusal. The way out was
to ask for a retake by hand, ten minutes of GPU.

Wanted: when the take in place is refused, score every candidate already on disk
(`best.candidates`) against the script as it is now, and put the best one in place when
it is better, before anything is bought. It costs no voice and no hearing, since each
take has its word record. The report says that a kept take came from disk and which rule
change let it pass.

Watch for: a take of another voice or another prompt is never a candidate, as today; a
changed `pronounce` changes the prompt, so only `lexicon`, bounds and level changes can
reuse a take.

### §UR157 What was heard where a refused name should be

Jogarei TV, 2026-12-28: the prepare report said `"Mewseum" not heard at 1.62 s` and
nothing else. Two very different faults read the same there: the voice said the name
wrong ("miozião", "miusião"), or it said it right and the transcriber spelled it another
way ("Museum"). The first wants a new `pronounce`, the second a `lexicon` entry. The
diagnosis was changed twice before the word records and the `<take>.takes.json` ledger
were opened by hand with a script.

Wanted: a refusal of a name carries what was heard in its place, and, where the line has
several takes, the tally over all of them, in the report and on the printed line:
`"Mewseum" not heard: "miozião" 3, "miusião" 2, "Museum" 1`. The ledger already keeps
the added words with their seconds, so the word aligned with the missing name is known;
`heard.compare` returns the refusal without it.

With the tally the answer can name the door: forms that vary from take to take point at
`pronounce`, and one stable form at `lexicon.also`, always for a person to confirm by
ear.

### §UR158 Trying spellings of a name before declaring one

Jogarei TV, 2026-12-28: to choose how a cloned voice should be told to say "Mewseum", a
throwaway script read five spellings in two real sentences with three seeds each on
VoiceStudio and transcribed the 30 clips (7 minutes). It refuted the spelling that
looked better on paper: "Miuzíam", already declared, passed 5 of 6, and "Miuzíum" and
"Miuzíom" 4 of 6. Without it the change would have re-read every line that says the
name, for nothing.

Wanted: a command that takes a name, some spellings, the declaration (voice, model,
language, lexicon) and one or more sentences, or finds the script's own lines that say
the name. It reads each spelling with a few seeds outside the takes folder, hears each
with the same transcribers as `prepare`, and prints per spelling how many reads pass and
what was heard in the others, with the clips' paths for a person to listen to. It prices
the run first and touches neither the script nor the takes.

### §UR159 Stopping when every take loses the same name

Jogarei TV, 2026-12-28: one sentence of the Mewseum analysis (chapter 6, "Pra fechar,
Mewseum é...") has nine scored takes in its ledger, and eight were refused for the same
single word, the game's name. Each run of `prepare` with `best_of: 3` bought more seeds
of the same prompt, and the consumer asked again in later runs. Seeds change the melody
and the pace; a name the map spells badly, or one the transcriber never writes as
declared, mostly fails again.

Wanted: when the last three takes of a line, counted over its ledger and not over one
run, are refused for the same word and have no other fault that a seed could mend,
`prepare` stops buying that line and says so: which word, how many takes, what was heard
in each, and that the script's `pronounce` or `lexicon` is what to change. A change to
either for that word, or an explicit retake, opens the line again. UR146 already stops
on a repeated missing word, but leaves refusals out (`best.repeated` answers no when
`refused` is set).

### §UR160 Find polyweave.toml above the video, or refuse by name

Met with `urdido prepare video.toml --language pt-BR --service voicestudio` run in
Jogarei's `outreach/video-apps`. The `[service.voicestudio]` table is in the
`polyweave.toml` at the repository root, two folders up. The command ended in a raw
Python traceback instead of a refusal.

By hand: found the cause in the traceback and passed `--root <repository>`.

Instead: look for `polyweave.toml` in the declaration's folder and then its parents, up
to the repository root, and say which file was used. When none is found, refuse in one
line that names the folders searched and the `--root` option.

### §UR161 Burned captions for the rendered kind

Met in Jogarei's `outreach/video-apps/video.toml`, a vertical 1080x1920 promo of the
`rendered` kind for LinkedIn and YouTube, where most people watch with the sound off.
The captions had to be in the picture, but the burned captions belong to the highlights
pass of the explainer and scenes kinds; a rendered cut only gets the SRT and VTT files.

By hand: the renderer (`stage.html` and `render.mjs` in that folder) reads each take's
word times, groups them into cues of at most three words, and draws them with the spoken
word highlighted. That is a second copy of the caption grouping urdido already owns, so
the burned words and the SRT can disagree after a retake.

Instead: let a rendered declaration ask for burned captions, with a style (font file,
size, colours, height in the frame, words per cue, highlighted word) and a way to hide
them in a span where the picture already shows the words, such as a closing address.

## Block E — The site (urdido's front door for a product manager)
