---
title: What urdido checks
description: What urdido refuses before it spends time or money, what it measures on the finished file, and what it checks on what goes out with the video.
sidebar:
  order: 2
---

urdido refuses what it can catch before it spends time or money, and measures what it
made before it says it is done. Each check below names what it refuses and what fixes it.

## Before anything is built

- **The declaration.** `urdido check` and every build refuse a key no table takes, with
  the nearest valid name, a missing required key, and a source without what its kind
  needs: the `[source]` keys and the tables its build reads (every kind a `[narration]`,
  a chaptered, scenes or illustrated video a `[cards]` declaration, a scenes or
  illustrated video `[video] folders`). The check follows the declaration into its narration script and storyboard and
  refuses a misspelled key there too, with the file and the nearest name. See
  [the declaration](/urdido/docs/reference/declaration/).
- **Every declared language.** A table keyed by language that lacks one `[video]
  languages` declares is refused by table, file and language: the cards' words, the
  script's lines and chapter titles, the opening's pace and proof, `[video] folders`, an
  `[anchors]` word and the thumbnail's words and title. A chaptered video's chapter title
  and an `introTitle` fall back to the recording's name and the default word.
- **Stale cuts.** `urdido check` names a built cut (the long one or a Short) whose takes,
  scenes or declaration changed since it was built; build it again before publishing.
- **Takes heard at once.** Every plan measures each placed take's speech by its sound
  (its silent lead-in and tail left out) and refuses two takes of one language heard at
  once; with `[narration] breath`, a shorter pause between takes is refused too.
- **Word times.** `urdido check` lists each bought take whose word times are missing or
  belong to an earlier take, and the build refuses one the same way, each with the command
  that writes them: `urdido words <video.toml> --language <l>`.
- **The opening.** Before any take is bought, an intro that opens on a preamble ("today
  we will...") or a first proof later than 20 seconds at the narrator's declared pace is
  refused.
- **The takes heard back.** Each bought take's transcript is aligned with its line. A word
  the script's `pronounce` map names that is missing or misheard refuses the take, with the
  second it should have been said; other differences are listed for review. Both sides are
  read alike first (numbers in digits or words, `%`, currency, Roman numerals, spelled
  letters), and the script's `lexicon` names the heard forms of a name that pass and those
  that refuse the take.
- **How a take sounds.** With the script's `prosody` (`min_range` in semitones, `max_rate`
  in syllables a second), each sentence of a bought take is measured, and a flat, rushed or
  falling-question sentence is listed for review with the bound it missed. Once a voice has
  five approved sentences, its takes are held to the ranges approved instead. A cloned
  voice's `reference`, the person's own recording, bounds its range, its rate and its
  [pauses](/urdido/docs/guides/narration/#a-voice-cloned-from-a-person).
- **A sentence that points at the picture.** In an explainer, a script sentence that opens
  a clause with a pointing word ("look", "check out", "olha", "veja", by language) is
  refused unless a shot under its line pins a footage `moment` to a word of that sentence.
  The script's `pointing` (`{"pt": ["olha"]}`) replaces a language's list, and an empty
  list turns the check off for it. `urdido check` and the build run this check.
  `urdido prepare` skips it, because it only buys the voice and builds no cut. A line read
  for its voice alone gets its take without a pinned shot.
- **Text.** `[text_checks]` refuses corrupted encoding, a glyph the declared font lacks,
  and text that overflows its box or splits a protected token.
- **Claims.** `[claims]` binds each spoken claim to its evidence and review.
- **Pauses and repetition.** An illustrated cut refuses a still held too long and footage
  reused past its limit.
- **Rejected media.** A beat that uses media a review rejected is refused, citing the
  review.
- **A recorded session.** A terminal chapter's selectors can be `required` or carry a
  `count`; a session that misses one is refused, naming the chapter and the selector.

## While and after it builds

- **A missing take.** A narrated cut is not rendered while a line with words has no
  current take in the build's language: the refusal names the lines, to buy with
  `urdido prepare`, or to declare `[video] silent` for a video with no narration. A plan
  and `--cards` draw without the takes.
- **Safe areas.** `[captions.safe_area]` holds captions out of the band a player covers;
  Shorts are held to the platform's controls where the provider runs.
- **Loudness and peaks.** The mix is held to `[audio]`'s target and true-peak ceiling,
  read off the finished file. A peak over the ceiling is refused with the fix: raise
  `[audio] margin` and rebuild.
- **Flashes.** The final check looks for a picture change that lasts one or two frames and
  comes back. A strong one (a white page between dark frames) is refused, naming its second
  and the clip; a faint one (a clip's own light leak) is reported for you to look at.
  `[qa] flash_refuse` and `flash_threshold` move the two levels. When the flash belongs
  to the footage (lightning in a trailer you cannot trim), `[qa] flashes = "warn"`
  reports it and lets the cut through.
- **Shorts.** A Short over a minute, a title over 60 characters, or the wrong number of
  hashtags is refused; one outside 20 to 55 seconds is advised. On-screen text the Short's crop
  would cut in half is advised with its second, where polyweave runs.

## A cut rendered elsewhere

`urdido review <file.mp4>` runs the finished-cut checks on a video another tool made, so
it does not have to be watched whole to catch them:

```sh
urdido review render/show.mp4 --with show.review-inputs.json
```

Each check reads only what it needs, so `--with` is optional:

| Reads | Catches |
|---|---|
| The MP4 alone | Flashes, loudness off -14 LUFS by more than 1 LU, true peak over -1 dBTP, a still or black picture held longer than 3 s |
| `segments`: `{"at", "length", "source", "from"}` per piece | The same stretch of footage shown twice, a piece that plays its clip's [closing card](/urdido/docs/guides/record-scenes/#the-closing-card) |
| `takes`: `{"file", "text", "at", "words"}` per take | A last word cut short |

A check it cannot run for lack of an input is listed as not checked. It writes
`show.mp4.review.html` and `.json` beside the file, with a frame at each piece's start
and at each finding, and exits 1 when it found anything.

## Which checks run through polyweave

urdido keeps the declaration, the timeline, the cuts, the cards, the mix and every check
over a cut. [polyweave](/urdido/docs/reference/extras/) keeps the media primitives
(`pip install urdido[polyweave]`), and only these steps ask it for one:

| Step | The polyweave primitive |
|---|---|
| Buying and pricing takes (`urdido prepare`) | `voice.lines` |
| The takes heard back, for a voice on your machine | `sound.speech` |
| Shorts held to the platform's controls | `video.safe_area` |
| A Short's length, loudness, peak and end | `accept.check` |
| On-screen text a Short's crop would cut, and footage descriptions (`urdido footage --describe`) | `picture.shows` |
| A quoted page and a recording against an instance | `capture.web` |
| Importing stock into the library, with its credits | `stock.fetch`, `provenance.credits` |
| A library candidate's preview frames | `reference.register`, `reference.frames` |

Every other check on this page is urdido's own, read with ffmpeg. A step whose primitive
cannot run says so with the primitive's name, and the cut goes on unchecked where the
check is advice.

## What goes out with the video

- **The thumbnail and its title.** Checked as a pair: a title over 60 characters, with no
  number, name or date, more than two words in capitals or an empty superlative, or a
  thumbnail that repeats a word of the title, is refused.
- **The thumbnail's pictures.** Each is media the storyboard declares, or is declared
  thumbnail-only with its reason, licence, author and URL.
- **The description.** Kept within the platform's limit without dropping a required credit.
