---
title: Narrate a video
description: Plan and buy the narration's takes, hear them back against the script, retake what was said wrong, and approve a voice.
sidebar:
  order: 2
---

The narration is bought from ElevenLabs with your own key, one take per line of the
script. urdido plans first and pays only when you say so, then hears every take back
against its line.

## Before you start

- The `narration` extra: `pip install "urdido[narration]"`.
- Your ElevenLabs key in `ELEVENLABS_API_KEY`.

## 1. Plan the takes

```sh
urdido prepare video.toml --language en
```

The plan lists what would be bought and what it costs, and makes no paid call. Nothing
is paid without `--authorize-take` and `--execute`; `--max-cost` caps the combined
estimate.

Before anything is bought, the opening check refuses an intro that opens on a preamble
("today we will...") or whose first proof comes later than 20 seconds at the narrator's
declared pace.

## 2. Buy them

Authorize each take by name, and execute:

```sh
urdido prepare video.toml --language en --authorize-take intro --authorize-take outro --execute
```

Each take lands under `narration/<language>/`, with a `.prov.json` beside it that records
how it was made.

### One run at a time

While it buys, `prepare` holds `.polyweave/prepare/EXECUTING.lock`, so two runs never
buy the same take. The lock records the run's process id, machine and start time. A
second `prepare` refuses while that process is still running, and the refusal names the
process and when it started. If the run was killed and the lock stayed behind, the next
`prepare` takes it over. It prints `took over a stale lock` and records the old owner
under `stale_lock_taken_over` in its report. A lock written on another machine is never
taken over, because `prepare` cannot tell whether that run has finished. Delete that lock
yourself once you know the other run has stopped.

## 3. Hear them back

Each bought take's transcript is aligned with its line.

- A word the script's `pronounce` map names that is missing or misheard refuses the take,
  with the second it should have been said.
- The script's `lexicon` names the heard forms of a name that pass and those that refuse
  the take:

  ```json
  { "Dolmen": { "heard": ["Dólmen"], "refused": ["Domem"] } }
  ```

  A form listed under `also` passes too, without refusing the others:
  `{ "Ubermosh": { "also": ["o bermos"] } }`. Use it for a name the transcriber spells its
  own way, and never for a common word: a real reading mistake would pass with it.
- Numbers, Roman numerals and spelled letters are read alike on both sides, so they raise
  no false alarm. Neither does a longer word written another way with the same sound in
  Portuguese (`Fuska` heard as `fuzca`), or a short spoken form (`pra` heard as `para`).

Re-buy a refused take with a reason:

```sh
urdido prepare video.toml --language en --retake intro --retake-reason "said the name wrong"
```

If a take has no word times, `urdido words video.toml --language en` writes them.

## 4. Hold how it sounds

The script's `prosody` (for example `{ "min_range": 3.0, "max_rate": 7.0 }`) lists a flat,
rushed or falling-question sentence for review, with the bound it missed. When you have
heard a take and liked it, record that:

```sh
urdido prepare video.toml --language en --approve intro
```

From five approved sentences on, that voice is held to the ranges you approved instead of
the typed bounds.

`prosody` also takes `"max_pause"`, the longest silence inside a take in seconds, and
`"max_inner"`, the longest one where the script writes no mark (a comma, a full stop, a
dash). A take over either is listed with the word before the pause.

### A voice cloned from a person

When the voice is a clone, the recording it was made from says how that person speaks. Name
it as the speaker's `reference`, or the script's own when one voice reads everything:

```json
"speakers": {
  "host": { "voice": "ab12cd34", "reference": "voices/host.flac" }
}
```

The path is relative to the declaration, and the recording must be inside the project.
Write the words it says beside it, in a `.txt` of the same name (`voices/host.txt`), with
three sentences or more and, if the voice asks questions, one question. urdido hears the
recording once on your machine and holds each take of that voice to it:

| Bound | From the recording |
| --- | --- |
| `min_range` | 65% of its narrowest sentence |
| `max_rate` | its fastest full sentence, plus 25% |
| `max_pause` | its longest pause at a mark, plus 25%, and never under 0.6 s |
| `max_inner` | its longest pause without a mark, plus 25%, and never under 0.35 s |

If a question in the recording does not rise at the end, a take's question may fall too.
Approved takes replace the bounds they give, and the recording replaces the typed ones.

Two endings are caught on every take, whether or not `prosody` is declared:

- **A last word cut short.** A transcriber often writes a word back whole from context
  ("noventa" when the voice said "no"). urdido measures the last word from its start to
  where the voice stops, per syllable of the word as written. Under 0.08 s a syllable the
  take is listed as `cut` and is not ready. A number the script writes in digits is not
  measured, since digits do not say how many syllables were spoken. `"min_pace"` in
  `prosody` changes the bound.
- **A statement that ends level** in a voice that closes falling. When the approved
  statements of a voice close at least 3 semitones down as a rule, a statement that
  closes less than 40% as far is listed for review. The close is the last 0.3 seconds
  before the voice stops, read from the take's samples, since a transcriber often ends
  the last word early. A close with too little voice to measure is not reported. A voice
  that closes level is never held to a fall, a question may rise, and an exclamation may
  close level or up.

The pitch these measures read is sharper with the `prosody` extra
(`pip install urdido[prosody]`, which brings numpy): it is read at 16 kHz, from a frame
every 10 ms. Without it, urdido reads a coarser 8 kHz track, frame after frame, and says
so once when it checks a take. A close measured on the coarser track reads level more
often than it is.

## 5. Review the voice on one page

```sh
urdido build video.toml --language en --plan
urdido voice video.toml --language en
```

`urdido voice` reads the cut's last plan and writes `review/voice.en.html` beside the
cut, with `review/voice.en.json` holding the same data for an agent. For every sentence
of every placed take, the page shows:

- the text and what was heard, with each refused, missing or added word marked;
- its waveform and pitch curve, and its range, rate, closing fall and last word's pace;
- the take kept, why, and how many takes it beat, where a [best-of](#the-best-of-several-takes)
  ledger is beside it;
- its second on the cut and the pause before it.

If the cut is built, the page also shows the frame on screen at each word a shot pins
a footage moment to.

### When a name is not heard

For each refused name, `prepare` prints what was heard in its place, counted over every take
of the line on disk:

```text
prepare: chapter-2: "Mewseum" not heard: "Museum" 2, "Meusião" 2, "O Emiusia" 1, in 7 takes;
the voice says it wrong: listen, then respell it in pronounce
```

The end of the line suggests what to change, and appears once two takes were refused:

| What was heard | What it suggests |
| --- | --- |
| Forms that vary from take to take | The voice says the name wrong: respell it in `pronounce` |
| The same form every time | The transcriber spells it its own way: add the form to the name's `also` in `lexicon` |

It is a suggestion, so listen to a take before you change the script. The same answer is in
the report's `needs_review` rows, as `instead`, `takes` and `change`.

### Try spellings before you choose one

A new spelling in `pronounce` reads again every line that says the name, so try it first:

```sh
urdido spell video.toml --language pt --name Mewseum --try Miuzíam --try Miuzíum
```

It prints how many clips it would read and what they cost. Add `--execute` to read them,
with `--max-cost` when the service is priced:

```text
"Miuzíam" (declared): 5 of 6 passed; heard instead: "Museum" 1
"Miuzíum": 4 of 6 passed; heard instead: "Miozião" 1, "Miusião" 1
```

Each spelling is read three times (`--seeds`) in the two shortest sentences of the script
that say the name, or in yours with `--sentence`. The spelling in the script is always read
too, so a new one has something to beat. `urdido spell` lists the path of every clip:
listen before you choose, because a pass is only what the transcriber wrote. The clips stay
in `.polyweave/urdido/spell`, apart from the takes, and the script is not changed.

## The best of several takes

A voice reads the same line differently each time. With `"best_of": 3` in the script,
`prepare --execute` scores each take it buys: words the hearing refuses, a last word cut
short, words heard differently, then prosody findings, in that order of weight. While a
take is not clean it is bought again, up to three takes and never past `--max-cost`, and
the take with the fewest faults is put in place. Between takes with the same faults, a
voice with a [`reference`](#a-voice-cloned-from-a-person) keeps the one whose pitch range
is nearest the recording's. The others stay beside it as
`<line>.retake-<time>.mp3`. Each new take is read with a seed the line has not used. If two
takes in a row are faulty only in the same words heard differently, buying stops: the
transcriber is misspelling those words, and another take would not change that.

Buying also stops when the line's last three takes were refused for the same name and
nothing else was wrong with them. Takes from earlier runs count. `prepare` names the word
and [what was heard in its place](#when-a-name-is-not-heard): change its `pronounce` or its
`lexicon` entry. To buy one more take anyway, ask for it with `--retake`.

`<line>.takes.json` beside the take lists each take's seed and scores, which one was kept
and why. A line whose text is unchanged is not bought again.

When the hearing refuses a take, the fix is often in the script: a name the transcriber
spells its own way needs an `also` form in the `lexicon`. After you add it, run
`prepare --execute` on the line again. It judges the takes already on disk by the current
script and, if one of them has fewer refusals than the take in place, puts it there. It
prints which take it was, and nothing is bought or transcribed. Listen to it: the take was
set aside for a reason. A changed `pronounce` is read aloud, so it always needs a new take.

Best of several costs little
on [a voice on this machine](#a-voice-on-this-machine), where a take costs time, not
credits.

### See why takes were bought again

Every take read under `best_of` is added to `.polyweave/urdido/takes.jsonl` in the
project's root, and `urdido takes` sums the log up:

```sh
urdido takes --days 1
```

It prints the takes bought per line, what refused them, the words most often heard wrong,
and any recording made twice. A word at the top of the list usually needs a spelling in
`pronounce`, or a better [transcriber](#a-voice-on-this-machine). Add `--video <name>` to
read one video and `--json` for a script; `--root` names the project when you run it from
another folder.

## A voice on this machine

A voice served on your own computer, such as VoiceStudio, costs GPU time instead of
credits. Declare it in `polyweave.toml` with no `prices`:

```toml
[service.voicestudio]
base    = "http://127.0.0.1:3900"
adapter = "voicestudio"
```

In the script, `voice` is the saved VoiceStudio profile id and `model` the engine
(`voxcpm2`, `omnivoice`). Name the service when you plan and buy:

```sh
urdido prepare video.toml --language en --service voicestudio --authorize-take intro --execute
```

The plan shows the seconds the takes should take instead of a price, and `--max-cost` is
not needed. Each take is transcribed on the same machine (polyweave's local
transcriber, which needs `faster-whisper`), so no transcription is bought either.

The local transcriber hears with faster-whisper's small `base` model, which mishears
languages other than English often enough to buy good takes again under `best_of`. Name a
better one in `polyweave.toml`:

```toml
[voice]
transcriber = "large-v3-turbo"
```

Or keep the quick model and ask the better one only about the takes it faults. In the
script:

```json
"second_hearing": "large-v3-turbo"
```

The transcript with fewer faults is kept. `urdido takes` lists the words both models lost:
those are the ones worth a listen.

### How exact the reading must be

People do not say Portuguese the way it is written: `leite` sounds like "leiti",
`estilingue` like "stilingue", `primeiro` like "primero". By default such a word counts as
right, and the take is kept. To refuse those takes too, ask for the written letters in the
script:

```json
"exactness": "exact"
```

| Value | A word is right when |
| --- | --- |
| `natural` (default) | it is heard as written, or as Portuguese is commonly spoken; "pra" for `para` passes too |
| `exact` | the transcript has its letters; only accents, punctuation, numbers and the forms you list in `pronounce` and `lexicon` may differ |

Another word is a fault at both levels (`escolha` for `escolhe`, `jogo` for `jogou`), and
so is a lost ending such as "portuguê". In other languages `natural` passes only two
spellings of the same sound.

`exact` judges what the transcriber wrote, and a transcriber often corrects the spelling of
what it heard. A take read "leiti" can still be written `leite` and pass. Expect `exact` to
buy more takes under `best_of`.

Each take's record keeps the service, the engine and the engine's licence. The
description's credit line names the service and engine that read the takes
(`Narration generated with voicestudio (voxcpm2).`) unless the storyboard declares its
own `generated` line. Some engines' weights forbid a channel that earns: OmniVoice's are
CC-BY-NC. Declare the channel as commercial and a take read by such an engine stops the
plan, naming the take and its licence:

```toml
[narration]
commercial = true
```

### Seed and instruction

VoxCPM2 reads a line differently on each run unless it is given a seed, and it takes a
direction as an instruction beside the text, not inside it. Declare both in the script,
or per speaker:

```json
{
  "seed": 7,
  "direct": "instruct",
  "question": "rising at the end, a real question",
  "directions": { "outro": "slow and warm, a farewell" }
}
```

- `seed`: a whole number from 0. An unchanged line is read the same way on every run.
- `direct = "instruct"`: each line's `directions` entry goes to the voice as an
  instruction, and its text is sent without the bracketed direction. The default,
  `"bracket"`, puts the direction in brackets before the text, as ElevenLabs reads it.
- `question`: the instruction for a take whose text ends in `?` and which has no
  direction of its own.

Changing the seed or a line's instruction means the take has to be bought again. A
take bought again with the same seed would read the same, so a `--retake`, or a take
that [best of several](#the-best-of-several-takes) buys again because it was cut
short, is read with the next seed. The seed of the take that passed is kept in
`seeds.json` beside the takes, and the take stays current under it until you change the
declared `seed`. A service that takes no seed or instruction refuses them by name
before anything is bought.

## Name your own lines

A script names its lines `intro`, `chapters` (each a `card` and a `result`) and `outro`,
the parts an explainer, scenes, illustrated or chaptered video places. A program that is
voice only, or a rendered video that places takes by name, can name its lines itself in
`lines`, in the order they are read:

```json
{ "lines": { "opening": { "en": "Good evening." }, "pitch-1-1": { "en": "A ball, low." } } }
```

Each name is the take's file name (`narration/en/pitch-1-1.mp3`), so it holds letters,
digits, `-` and `_`. `read_by`, `say`, `given` and a refusal all use the same names.
Beside `intro`, `chapters` and `outro`, these lines come after them.

A declaration that only buys a voice needs no `[source]`: `[video]` and `[narration]`
are enough for `urdido prepare`, and `urdido check` reads only what the narration reads.

## Two voices

The script declares `speakers` (`{ "tuki": { "voice": "..." } }`) and `read_by`
(`{ "chapter-2-result": "tuki" }`). Each speaker's lines are bought in its voice, and
changing a line's speaker makes it a retake. A speaker's `name` opens its first caption
after another voice (`Tuki: ...`).

A line's own `delivery` (`{ "chapter-2": { "style": 0.9 } }`) and `directions` (a
bracketed direction the voice reads before the text) make it its own purchase; changing
either is a retake.

## Respell what the voice reads

The voice reads the script's text and the captions show it. When the voice says a word
wrong, respell it for the voice alone in `pronounce`, per language:

```json
{ "pronounce": { "pt-BR": { "Steam": "Stím", "91%": "noventa e um por cento" } } }
```

A key is swapped wherever no letter or digit touches it, so a key that ends in a symbol
(`91%`) works too. When you hear the take back, the respelled sound counts as the written
word, so `Stím` passes for `Steam`.

When a whole line should be read differently from how it is written, give the line a
`say` text, per language:

```json
{ "say": { "intro": { "pt-BR": "Tem noventa e um por cento no Stím." } } }
```

The voice reads the `say` text, after any `pronounce` swaps. The captions and the
hearing still use the written line. Changing a `say` text makes the line a retake. A line
named in `by_sentence` cannot take a `say` text, because its sentences are cut from the
written text: respell its words with `pronounce` instead.

## A take you did not buy

A line can be read by someone at a microphone, or by a voice engine of your own. Give
the script its file, per line and language, as a path from the takes folder (or an
absolute one):

```json
{ "given": { "intro": { "pt-BR": "../voz/abertura.mp3" } } }
```

Every source kind places a given take as it places a bought one: the mix, the captions
(from the line's text) and the finished-cut checks read it. `urdido prepare` never
plans or buys it, and naming it in `--take` or `--retake` stops the plan, so the file
is never written over. It is never sped up by `tempo`. A line given in one language is
still bought in the others. A line named in `by_sentence` cannot be given.

A given take has no word times until you ask for them: `urdido words video.toml
--language pt-BR` writes them, as for a bought take. The record is written beside the
given file (`abertura.words.json` here), so it lands in that file's folder, wherever
it is. `urdido check` names the language you declared and the record's path, whatever
the given file's folder is called.

## Sentence by sentence

A line read as one take runs its sentences together. Name the line in the script's
`by_sentence` and each sentence is bought as its own take, with the line's voice,
delivery and direction:

```json
{ "by_sentence": ["chapter-2"], "breath": 0.35 }
```

Authorize the line as usual (`--authorize-take chapter-2`). `prepare` buys
`chapter-2.s1.mp3`, `chapter-2.s2.mp3` and so on, hears each one back, and joins them into
`chapter-2.mp3` with `breath` seconds of silence between sentences (0.35 by default).
Every cut reads the joined take as it reads any other.

Retake one sentence alone by its number, and the line is joined again:

```sh
urdido prepare video.toml --language en --retake chapter-2.s3 --retake-reason "rushed" --authorize-take chapter-2 --execute --max-cost 1
```

`--retake chapter-2` buys every sentence of the line again. Changing `breath` joins the
line again without buying anything.
