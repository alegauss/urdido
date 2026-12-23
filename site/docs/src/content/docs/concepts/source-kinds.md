---
title: Source kinds
description: What each kind of urdido video is made of (explainer, scenes, illustrated, chaptered, rendered), which pipeline builds it, and how to choose.
sidebar:
  order: 1
---

A video's `[source] kind` says what the video is made of, and so which pipeline builds it.
Each kind needs the keys listed in
[the declaration](/urdido/docs/reference/declaration/#source-kinds).

## Choosing the kind

| The video is | Kind |
|---|---|
| Narration over footage, with keywords called out | `explainer` |
| The product filmed scene by scene | `scenes` |
| Editorial cards and declared media, beat by beat | `illustrated` |
| One recording cut into chapters | `chaptered` |
| A picture another tool renders (a page, Remotion, Blender) | `rendered` |

## explainer

Narration over footage. `[source] shots` names a JSON file listing, for each take, the
shots that play under it: a source id with its start second, and optionally a fixed
`dur`, a `speed` and a crop `box`. Shots without `dur` share what is left of the line.
Footage is read from `<footage>/src/<id>.mp4` (`footage` defaults to `footage`), or from
a film of your own named `<kind>:<scene>`, read from `<footage>/<kind>/<scene>.webm`: a
`terminal:<scene>` or a `page:<scene>` (see [Record scenes](/urdido/docs/guides/record-scenes/)).

An explainer reads the script's `intro`, each chapter's `card` and `result`
(`chapter-<n>`, `chapter-<n>-result`) and `outro`, in that order. A segment that names
any other take, such as a line from the script's `lines`, stops the plan and names it.

A shot's start can be `"auto"`: the first stretch it needs past the clip's black lead-in,
logos and still cards, read from the clip's index (`urdido footage`). A shot's `moment`
(a second of the source) and `word` land that frame on the word, solved from the take
each plan, so a retake moves the shot with it.

Instead of a second, a shot's `at` or `moment` can name what it wants to show:
`{ "find": "the big monster" }`. urdido asks a local vision model what each shot of the
clip shows ([Index a footage clip](/urdido/docs/guides/record-scenes/#index-a-footage-clip))
and starts on the shot whose description holds the phrase; `--plan` prints the shot it
chose and what it shows. A phrase no shot shows stops the plan, listing what the shots
show.

Keywords declared under `callouts` in the shots file appear when the take says them,
found in the take's word times; one with a `def` stays longer and shows its definition.
The title, the callouts and the closing card are drawn in the styles `[source] styles`
names, with the closing words from `[source.closing.<language>]`. `[description]` with
`[source] sources` writes the description with chapters and the credits of the clips the
cut shows; a clip without a credit stops `--plan`.

The takes are mixed over the `[music]` bed as every kind mixes them: the bed brought to
its `reference` loudness, ducked to `under` beneath each line and `between` them, and the
whole held to the `[audio]` target and peak. An explainer's bed sits lower by default
(`between` 0.14, `under` 0.09), where the explainers made before this mixer sat.

### Shots from the media library

A clip someone else made, such as a game's trailer, is played from the media library,
which keeps where it came from and who reviewed it. urdido never downloads one: you do,
and the library records the local file with its origin. Describe the origin in a JSON
file (`url`, `title`, `author`, `license`, `retrieved_at`) and import the clip:

```sh
urdido library import library.json --id trailer --expected-sha256 new \
  --file footage/trailer.mp4 --metadata trailer.json
```

The clip's rights stay `unknown` until a review approves them and accepts the stretches
the cut may play. Write the review as a record and pass it, with the catalogue's SHA-256
that `urdido library inspect library.json` prints:

```json
{
  "reviewer": "you", "date": "2026-12-14", "reason": "the studio allows this use",
  "rights": { "status": "approved" },
  "ranges": [{ "id": "gameplay", "status": "accepted", "start": 20, "end": 40 }]
}
```

```sh
urdido library review library.json --id trailer --expected-sha256 <sha256> --record review.json
```

Declare the catalogue as `[source] library = "library.json"`, and a shot names the
candidate and one of its accepted ranges:

```json
{ "src": "library:trailer", "range": "gameplay" }
```

The shot starts where the range starts unless it gives its own `at`, and it carries the
clip's credit into the description. The plan stops when the candidate's rights are not
approved, when the range was not accepted, when the shot plays outside it, or when the
file's bytes are no longer the ones reviewed.

## scenes

A product filmed scene by scene. `[source] listing` names the scene list a recording
leaves; each line plays over its own scene, held on its last frame when the scene is
short or played faster when it is long. `[[record.step]]` declares the commands that
record the scenes, and `urdido record` runs them in order.

A vertical cut of a scenes video keeps a 9:16 window of each 16:9 scene, centred by
default. Where a scene's entry in the list carries `focus` (`[{"at": 3.2, "box": {"x",
"y", "width", "height"}}]`, in the clip's seconds and pixels), the window moves onto each
box from its second, eased over 0.6 s and held inside the picture; a mark with no box
brings it back to the centre. The recording driver writes these marks: pass
`storyMoves(page, { mark })` a function that keeps each box it hears (see
[Record scenes](/urdido/docs/guides/record-scenes/#pace-a-product-recording-to-its-narration)).

## illustrated

Editorial illustrations: `[source] declaration` names a storyboard of beats per take,
each a card layout or a clip of declared media with its licence. A claim with a `value`
(a price, a figure) is held for review unless the voice says that number at its anchor.
This kind runs the most checks before it renders anything: see
[What urdido checks](/urdido/docs/concepts/checks/).

## chaptered

One recording of a product, cut into chapters. `[source] folder`, `recording` and
`chapters` name the recording, its `chapters.json` and how many chapters it holds. The
build adds the cards, the opening, push-ins on what the recording marked, and the cuts:
the full video, a teaser, a chapter clip and its vertical cut.

The recording leaves a `chapters.json` beside it, and `urdido check` reads it against
[its shape](/urdido/docs/reference/declaration/#the-side-files): each chapter's numbered
title, its start and end, and its marks. The cards draw from the `[cards]` theme and
words that the same reference lists.

To start one, copy `examples/chaptered-video` from the repository: `make_media.py` makes
a stand-in recording, its `chapters.json` and two fonts, and the video builds as it is.
Then point it at your product's recording and replace the theme's fonts, colours and
words with your brand's.

Narrated in two languages, give each its own recording, so recording one never
overwrites the other:

```toml
folder = { en = "recordings/story-en", "pt-BR" = "recordings/story-pt-BR" }
```

## rendered

The picture is drawn by another tool and handed over finished: a video (alpha allowed,
such as ProRes 4444 or qtrle) or a frame sequence. urdido does everything else: the
narration placed and mixed over the music at the `[audio]` loudness, the captions, the chapters in the
description, the checks, and the Shorts and upload that follow from any cut.

```toml
[source]
kind = "rendered"
picture = "render/show.mov"         # or "render/frames/%05d.png" with fps = 30
timeline = "render/timeline.json"
```

A frame sequence needs `fps`: its rate is never guessed. The cut is composed at
`[video] frame` (1920x1080 unless declared) and at the picture's rate, so a vertical
video declares its frame:

```toml
[video]
name = "show-vertical"
languages = { pt-BR = "por" }
frame = [1080, 1920]
```

A picture drawn smaller than the frame is scaled up to it, as long as it has the frame's
shape: a 540x960 picture fills a 1080x1920 frame. A picture of another shape (a 16:9
picture in a vertical frame) stops the build with both sizes named, rather than being
stretched.

The timeline places what the picture does not carry:

```json
{
  "takes": [{ "take": "intro", "at": 0.4 }, { "take": "chapter-1", "at": 9.2 }],
  "footage": [
    { "src": "footage/src/dolmen.mp4", "at": 3.0, "from": 12.0, "length": 6.0, "sound": -6 }
  ],
  "sounds": [{ "file": "sfx/hit.wav", "at": 9.0, "gain": -3 }],
  "chapters": [{ "at": 0, "title": { "pt-BR": "Abertura" } }],
  "length": 64.0
}
```

- `takes` names the script's lines; their takes are bought with `urdido prepare` as for
  any kind. A take that would run past the picture's end stops the plan.
- `footage` lays a span of a clip under the picture, seen where the picture is
  transparent. A span that runs into the clip's
  [closing card](/urdido/docs/guides/record-scenes/#the-closing-card) stops the build.
  A span is silent unless its `sound` says otherwise: `true` plays the clip's own sound,
  a number plays it at that gain in dB. A span asked to sound whose clip has no audio
  stops the build.
- `sounds` places one-shot effects: a `file` at a second `at`, with an optional `from`
  (where in the file to start), `length` (all of it by default) and `gain` in dB. A sound
  that would run past the picture's end stops the plan.
- `length`, where given, must agree with the picture's own length within a frame.

The footage's sound and the effects are mixed with the narration, under which the bed
ducks as `[music]` declares, and the whole is brought to the `[audio]` loudness.

### A long picture over many spans

Each footage span is cut to its own piece first, a few at a time, under
`parts/rendered/picture.mp4.pieces/`. The picture is then laid over the joined pieces in
one pass, and the pieces are deleted once it is done. While that pass runs, the build
prints how far it has got every 15 seconds, for example `Sound and picture: the picture
over its footage: 312 of 624 s`. If ffmpeg reaches no later time for 300 seconds, the
build stops it. It then refuses with the file and the second it got to, so a stuck build
never looks like a slow one. On a slow machine, set `URDIDO_STALL_SECONDS` to allow
longer.

### The bed under footage that sounds

By default the bed ducks only under the takes, so it keeps playing under a span whose
clip plays its own sound, and a trailer's song and the bed are heard together. Give the
bed a level for those spans with `[music] footage`:

```toml
[music]
bed = "music/bed.mp3"
footage = 0      # gone under footage that sounds; 0.1 keeps a trace of it
```

The bed eases to that level over the same `ramp` as under a take and comes back after
the span. Where a take and a sounding span meet, the lower of the two levels holds.
Spans without `sound`, and the one-shot `sounds`, leave the bed as it is.

Stepping a page by a clock into frames stays with whatever draws it.

## A silent video

A chaptered or rendered video can have no narration at all. Say so in the declaration
and leave `[narration]` out:

```toml
[video]
name = "walkthrough"
languages = { en = "eng" }
silent = true
```

A silent chaptered video titles its chapters from the recording's `chapters.json`. A
silent rendered video places no take: a timeline that names one is refused. Footage
sound, effects and a `[music]` bed still play; with none of them, the video has no audio
stream. `urdido check` refuses a silent video that declares `[narration]`, and a silent
explainer, scenes or illustrated video, whose parts are narrated.

## A drawn host on screen

In an explainer or a scenes video, `[presenter] sprites` names a folder of
`<pose>-closed.png`, `-half.png` and `-open.png`; the mouth follows each take's loudness,
closed between lines. `poses = { "chapter-2" = "pointing" }` changes a line's pose, and
`[presenter.by_speaker.<name>]` gives a speaker its own host.

## A kind of your own

A package adds a kind by registering a function `pipeline(build) -> int` under the entry
point group `urdido.sources`. `[source] kind` then names it, and the build hands it the
loaded declaration with its roots, folders and finishing stages.

## Variants

Any video can be built as a variant of another: `[video] base = "../published"` lays the
variant's tables over the base's and reads its files from a view of the base folder with
the variant's own files laid over, made of hard links so no footage is copied. A JSON side
file both hold is merged, so a variant storyboard can carry only the scene lists it
changes.
