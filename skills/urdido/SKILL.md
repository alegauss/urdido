---
name: urdido
description: Declare and build a narrated video with urdido - write its video.toml, pick a source kind (explainer, scenes, illustrated, chaptered), check the declaration, buy and hear back the takes, build, read what the checks refused, cut Shorts, draw the thumbnail and record scenes. Use whenever a task creates, edits or builds a video with urdido (marketing's japode/*, shio/promo, turing/wordpress, or a new one), or when a build, check or take is refused and you need to know what fixes it. Trigger words: urdido, video.toml, urdido build, urdido check, urdido prepare, urdido shorts, urdido thumbnail, urdido record, storyboard, shots.json, narration takes.
---

# Declaring and building a video with urdido

A video is one `video.toml` and the side files it names. urdido reads it, refuses what
it can catch before spending time or money, builds, and measures the result. The
manual is https://alegauss.com/urdido/docs/, and its pages are in the urdido repository
(`D:\Git\alegauss\urdido\site\docs\src\content\docs`): start with
`getting-started/first-video.md`, keep `docs\specs\declaration.md` open for every key
(its second half, "The side files", gives the script's, the cards' theme and words,
the storyboard's, the shots', the highlights' and the claims' keys, and a chaptered
recording's `chapters.json`, which `urdido check` reads), `concepts/source-kinds.md`
for the kinds of video and `concepts/checks.md` for what refuses. A new chaptered video
starts from a copy of `examples/chaptered-video`, whose `make_media.py` makes stand-in
media, so it builds before the product is recorded.

## The order of work

1. **Check the declaration first.** `urdido check video.toml` refuses an unknown key
   with the nearest valid name, and a table keyed by language (cards words, script
   lines, `[video] folders`, an `[anchors]` word) that lacks a declared language, and a
   table the kind's build reads (`[narration]`; `[cards] declaration` for chaptered,
   scenes and illustrated; `[video] folders` for scenes and illustrated). Fix
   the key or the table; never work around a refusal. A `stale:`
   line names a built cut (the long one or a Short) older than its takes, scenes or
   declaration: build that cut again before publishing it. A `words:` line names a
   bought take without current word times and the `urdido words` command that writes
   them.
2. **Buy the takes, then hear them.** `urdido prepare video.toml --language <l>` plans
   the narration (nothing is paid without `--authorize-take` and `--execute`). A voice
   on this machine (VoiceStudio: a `[service.<name>]` in `polyweave.toml` with no
   `prices`, `voice` the profile id, `model` the engine) is named with `--service`,
   planned in seconds, needs no `--max-cost`, and is transcribed locally; the
   credit line names the service and engine each take recorded, and `[narration]
   commercial = true` refuses a take on a non-commercial engine (OmniVoice). On
   VoiceStudio the script (or a speaker) may declare `seed` (reads an unchanged line
   the same way), `direct = "instruct"` (a line's `directions` entry is sent as an
   instruction, not bracketed) and `question` (the instruction for a `?` take); a
   retake or a best-of rebuy steps the seed, and `seeds.json` keeps the one that passed. The
   opening gate refuses a preamble or a first proof later than 20 s before anything is
   bought. Two voices: the script declares `speakers` (`{ "tuki": { "voice": ... } }`)
   and `read_by` (`{ "chapter-2-result": "tuki" }`); each speaker's lines are bought in
   its voice, and changing a line's speaker makes it a retake. A speaker's `name` opens
   its first caption after another voice (`Tuki: ...`) in the SRT and VTT. A line's own
   `delivery` (`{ "chapter-2": { "style": 0.9 } }`) and `directions` (a bracketed
   direction the voice reads before the text) make it its own purchase; changing
   either is a retake. A line the script names in `by_sentence` is bought one take per
   sentence (`chapter-2.s1.mp3`, ...), each heard back, and joined into the line's take
   with `breath` seconds between (0.35 by default); `--retake chapter-2.s3` buys one
   sentence again and joins the line anew.
   `pronounce` respells a word for the voice alone (`{ "pt-BR": { "Steam": "Stím",
   "91%": "noventa e um por cento" } }`, a key matched where no letter touches it), and
   a line's `say` (`{ "intro": { "pt-BR": "..." } }`) is the text the voice reads instead
   of the written one, never for a `by_sentence` line; the captions and the hearing keep
   the written text, so send the script as written, never respelled.
   A line read by a person or by an engine of your own is `given`
   (`{ "intro": { "pt-BR": "../voz/abertura.mp3" } }`, from the takes folder): every
   kind places it, `prepare` never buys it (a `--take`/`--retake` of it is refused),
   `tempo` never stretches it, and `urdido words` gives it word times.
   A voice-only program or a rendered video names its own lines in the script's `lines`
   (`{ "opening": {...}, "pitch-1-1": {...} }`, read in order, each name a take's file
   stem), instead of fitting them to intro/chapters/outro, which the other kinds need;
   a declaration that only buys a voice holds `[video]` and `[narration]`, no `[source]`.
   After purchase, a word the `pronounce` map names that the take did not say
   refuses it: re-buy with `--retake <take> --retake-reason "<what was wrong>"`. The
   script's `lexicon` (`{ "Dolmen": { "heard": ["Dólmen"], "refused": ["Domem"] } }`)
   refuses a name heard wrong; numbers, Roman numerals and spelled letters are read
   alike on both sides, so they raise no false alarm. The script's `prosody`
   (`{ "min_range": 3.0, "max_rate": 7.0 }`) holds a flat, rushed or falling-question
   sentence for review; once the owner has heard a take and liked it,
   `urdido prepare video.toml --language <l> --approve <take>` records it, and from five
   approved sentences on that voice is held to the ranges approved instead. A cloned
   voice declares `"reference": "voices/host.flac"` (in its speaker, or the script), the
   person's own recording with its words in `voices/host.txt`: range, rate and pauses are
   held to it, so declare it before typing bounds. Never slow a take with `tempo` to fix
   its rhythm; a pause listed as splitting a phrase is a line to reword. Every
   take's last word is measured where the voice stops: under 0.08 s a syllable it is
   `cut` and the take is not ready (a transcriber writes a cut word back whole, so the
   hearing alone misses it); a voice whose approved statements close falling has a
   level close listed too (read in the last 0.3 s before the voice stops; a question or
   an exclamation is never held to the fall). `"best_of": 3` in the script buys a
   faulty take again (up to three, within `--max-cost`) and keeps the best scored;
   `<line>.takes.json` says why, and `urdido takes --days 1` (`--json`) sums up the
   project's log: what refused the takes, the words most often heard wrong, and any
   recording made twice. Read it when a narration takes many takes.
   `"second_hearing": "large-v3-turbo"` in the script asks a better local transcriber
   about the takes the first one faults; only the words both lost need a person's ear.
   For a refused name `prepare` prints what was heard instead over all its takes, and
   what that suggests: forms that vary, `pronounce`; one form, `lexicon`. Listen first.
   Before changing `pronounce`, `urdido spell video.toml --language <l> --name <name>
   --try <spelling>` prices, and with `--execute` reads, each spelling in the script's own
   sentences and says how many reads were heard right; it touches neither script nor takes.
   Three takes in a row refused only for the same name stop the buying of that line.
   A name spelled its own way goes in `lexicon` under `also`, never a common word; run
   `prepare --execute` on the line after it, and a take on disk that now passes is put in
   place with nothing bought. A changed `pronounce` needs a new take.
   `"exactness"` says how close the reading must be: `natural` (default) passes
   Portuguese as spoken ("stilingue", "primero"), `exact` wants the written letters.
   To judge the voice, `urdido voice video.toml --language <l>` (after a `--plan`)
   writes `review/voice.<l>.html` and `.json`: each sentence heard, marked, its curves,
   kept take and place on the cut. Read that file instead of re-deriving it.
3. **Plan before you render.** `urdido build video.toml --language <l> --plan` stops
   at the timeline; read the plan (`<name>.<l>.plan.json`) before a long encode.
   A cut held to a limit declares `[video] max_seconds`, which the plan refuses past
   with the longest pieces; shorten the cards with `[cards] seconds`, `title` and
   `closing` rather than re-recording the product to fit.
4. **Build.** `urdido build video.toml --language <l>`; `--cut all` builds every cut
   (the long one, then each chapter or Short, an explainer's `urdido shorts` too) and
   skips one built from today's inputs. The final verification measures
   loudness, true peak and flashes on the finished file; a refusal names the second and
   the clip, and its `remedy:` line the setting that moves the limit (`[audio] margin`,
   `[qa] flash_refuse`, or `[qa] flashes = "warn"` for a flash the footage carries).
5. **Publish.** `urdido thumbnail video.toml --language <l> --check` checks the title
   and thumbnail as a pair; `urdido shorts video.toml --language <l>` cuts the Shorts,
   and `urdido shorts --measure <file.mp4>` holds a Short any tool made to the same
   bounds (length, loudness, true peak, frozen end). Text the Short's 4:3 crop would
   cut in half is advised with its second (polyweave reads where it sits); reframe that
   shot's `box` rather than ship it. A picture with its own edge graphics (a TV
   program's lower third) takes `[shorts.rules] fit = "width"`: the whole width over
   its own blurred fill (`fill_blur`, `fill_dim`). A Short that ends on its own address
   names it in its cut: `pointer = [lead, key]` (or by language), over
   `[shorts.pointer.<l>]`. A video urdido did not build is
   cut too: `[shorts] video` and `transcript` (its word times), and each
   `[[shorts.cut]]` a `start` and `length` instead of `takes`.
   A `[shorts]` table declares one cutter: `declaration` alone (the scenes selection,
   `--cut short:<c>`) or the `urdido shorts` keys, never both. A video that declares
   `[endscreen]` (`next`, the video that continues the subject; `seconds`, 5 to 20; up
   to two `cards` at a second, or at `"drop:1"` before the largest drop of the report
   `[endscreen] retention` names) gets `<name>.<l>.endscreen.json` beside the description,
   for Studio. An explainer's `[source] end` must hold the end screen, plus 2 s for the
   closing words, which stop where it starts; a scenes, illustrated or chaptered full
   cut gains that many seconds on the cards' backdrop, with no words, after its last
   card.
   `urdido upload video.toml --language <l>` lists what it would send to YouTube (the
   cut, thumbnail, each caption track, the playlist) and the quota it spends; it sends
   only with `--execute`, once per cut, the OAuth folder outside the repository (the
   day's quota is booked there). `--publish-at <time with zone>` schedules a private
   upload; once up, `--sync`, `--retitle` and `--retire private|unlist|delete` (private for a claimed cut; delete needs
   `--confirm-delete`) work on its `<name>.<l>.upload.json` record. A video rendered by
   another tool is checked with `urdido review <mp4> [--with inputs.json]` (flashes,
   loudness, held stills; with segments, reused footage and closing cards; with takes,
   cut last words) instead of being watched whole. An MP4 another
   tool rendered goes up with `--file <mp4> --title ... [--description, --chapters,
   --thumbnail, --captions <l>=<srt>]` instead of a video.toml, with the same record.
6. **Read the curve.** `urdido retention <Studio CSV> --captions <cut.srt> --plan
   <plan.json>` names each drop with the sentence heard. For a variant (`[video] base`,
   with `[video] published` its URL), add `--video video.toml --out <report.json>`, and
   `--against <the earlier report>` to compare it with the cut it replaced. `urdido
   funnel <Studio content CSV> [--traffic <sources CSV>]` names each video's first
   broken link (impressions, click-through, average viewed, subscribers per view).

From Python the same steps are `urdido.check(path)`, `urdido.load(path, language)` and
`urdido.make(path, language, plan=True, ...)`, the options by keyword; never fill an
`argparse.Namespace` or import `urdido.build.Build`.

## Choosing the source kind

- Narration over Creative Commons footage, with callouts: `explainer`. A shot's
  `at = "auto"` starts past the clip's black lead-in, logos and still cards (the plan
  prints the second chosen; `urdido footage <file>` writes the clip's index of shot cuts,
  black and still stretches beside it), and a clip without a `[source] sources` credit stops
  `--plan`. A shot's `moment` (a second of the source) and `word` land that frame on
  the word, solved from the take each plan, so a retake moves the shot with it. Never
  read a second off a contact sheet: `at` or `moment` can be `{ "find": "the big
  monster" }`, the shot a local vision model says shows it (`urdido footage <file>
  --describe` prints what each shot shows; the plan prints the one chosen). A trailer's
  closing card is never played once known: `urdido footage <file>` prints where it
  starts, and `--end <s|none>` confirms a guess (`scene`) by eye. A
  sentence that points at the picture ("olha", "look") is refused until a shot pins a
  `moment` to one of its words; the script's `pointing` changes a language's words.
  `prepare` never runs that check (it builds no cut), so a voice-only line needs no
  `pointing` setting to get its take.
  Someone else's clip (a trailer) is never downloaded by urdido: download it yourself,
  `urdido library import` it with its origin, have a person `review` its rights and
  ranges, declare `[source] library` and play it as `{"src": "library:<id>", "range":
  "<range>"}`; the plan refuses unapproved rights, an unaccepted range or changed bytes.
- A picture another tool draws (a page stepped by a clock, Remotion, Blender):
  `rendered`, with `[source] picture` (a video, or frames with `fps`) and a `timeline`
  JSON of takes, footage spans under the picture (silent unless `"sound": true` or a
  gain in dB), one-shot `sounds` (`file`, `at`, `gain`) and chapters; urdido mixes,
  masters, captions and checks it. `[music] footage = 0` takes the bed away under a span
  that sounds (a trailer's own song). A vertical one declares `[video] frame = [1080,
  1920]`; the picture must have the frame's shape (smaller is scaled up). Never copy
  urdido's mix into a renderer of your own. The picture pass prints how far it got; an
  ffmpeg that stops moving for 300 s is killed and refused by name
  (`URDIDO_STALL_SECONDS` gives a slow machine longer), so never kill it by hand.
- A video with no voice (a chaptered or rendered one): `[video] silent = true` and no
  `[narration]`; never fake an empty script and takes folder. Chapter titles come from
  the recording, and with no footage sound, effect or bed it has no audio stream.
- A product filmed scene by scene (`urdido record` runs the declared steps): `scenes`.
  A shell session shown in an explainer is declared as `[terminal.scenes.<name>]
  commands`, run for real by `urdido terminal` and filmed by `film-terminal.mjs`;
  never write a terminal's output by hand. A quoted page is declared as
  `[page.scenes.<name>] url` and `find` (the sentences), filmed by `urdido page` with
  each sentence found and highlighted into `footage/page/<name>.webm` (the
  `page:<name>` shot); a sentence the page no longer prints stops the film.
- Editorial cards and declared media per beat: `illustrated`. A claim with a `value`
  (a price, a figure) is held for review unless the voice says that number at its
  anchor, and its `card` (`title`, `old`, `change`, `note`) is drawn at that word.
- A drawn host on screen (explainer or scenes): `[presenter] sprites` names a folder of
  `<pose>-closed.png`, `-half.png` and `-open.png`; the mouth follows each take's
  loudness, closed between lines. `poses = { "chapter-2" = "pointing" }` changes a
  line's pose, and `[presenter.by_speaker.<name>]` gives a speaker its own host, shown
  only while that speaker's lines run.
- A series of one structure (a program of games, of products): write its template once
  and `urdido expand <template.json> <items.json> --out <folder>` fills a script and a
  storyboard, one chapter per item; an item lacking a field is refused by name. Given a
  folder of item files and `--language`, it expands and builds only the programs whose
  data or template changed, each from the template's `video` text.
- One recording cut into chapters: `chaptered`. Narrated in two languages, give each
  its own recording: `folder = { en = "<recordings>/story-en", "pt-BR" =
  "<recordings>/story-pt-BR" }` (and `record_command`, `newer_than` the same way), so
  recording one never overwrites the other. The recording script imports the shared
  driver from `@alegauss/urdido-record` (`recording/moves` for the pointer and slow
  scrolls, `recording/clock` for chapters paced to the takes and `chapters.json`), never
  a copy of it.
- A second opening of a published video: keep the kind and add `[video] base =
  "../published"`; the variant carries only what changes.

## Rules urdido keeps, and you keep with it

- Nothing on screen is staged: a scene is the product working, an agent appears through
  its real session's record.
- A product's brand, words and URLs live in the declaration, never in urdido's code.
- Media is never versioned; scripts, declarations, `.prov.json`, a clip's `.index.json`
  and ledgers are.
- A path starts at the declaration's folder or a root it declares under `[roots]`.

## When urdido gets in the way

Anything done by hand, a value the declaration cannot express, or a check that missed
what the owner caught is a missing urdido feature: file it through the
`urdido-friction` skill, in the same session, before writing the workaround.
