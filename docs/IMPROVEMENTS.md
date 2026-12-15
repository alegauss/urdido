# Improvements

## Block A — Package foundation (urdido installable from PyPI)

## Block B — The engine extracted (videomaker without marketing)

### §UR43 The lint baseline the import left

Where it happened: UR21 merged marketing's `video-maker/` history into `src/urdido/` and
`tests/`. That code was written without ruff, and on arrival `ruff check` reported about
2,100 findings (1,916 of them E501 at 88 columns, then I001, B023, F811, B905, UP035,
F401) and `ruff format --check` wanted to rewrite 87 files.

What was done: reformatting would have buried every module's history under one commit,
which is what the history import exists to keep. So `pyproject.toml` carries a generated
baseline: `[tool.ruff.lint.per-file-ignores]` lists each imported file with exactly the
codes it broke, and `[tool.ruff.format] exclude` lists the 87 unformatted files. New
files are held to the full rules.

What to do: pay the list down module by module, preferably with the change that next
touches the module, so blame moves with real work. Safe fixes (`ruff check --fix` for
I001, F401, UP035, UP037, UP017) can go in one pass. B023 (a closure over a loop
variable) and B905 (`zip` without `strict`) are possible bugs and need reading, not
suppressing. A file leaves both lists once it is clean, and nothing is ever added.

**Done when** both lists in `pyproject.toml` are gone and `ruff check` and `ruff format
--check` pass on the whole tree.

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

### §UR135 A scene's vertical cut follows what was clicked

`assemble/scenes.py:223-226` cuts a 9:16 version of a 16:9 scene at its centre, full
height ("a scene carries no focus box to follow"). The Viglet Shio promo's console
scenes keep their working area on the left, so the vertical cut loses the control the
narration is about. A chaptered recording already carries `focus` marks
(`sources/recording.py`), and the push-in follows them; a scene listing does not.

The recording driver can now hear each clicked or typed-into element's box:
`storyMoves(page, { mark })` in `js/recording/moves.mjs` (UR15). Have a scene recording
keep those marks in its `cenas.json` entry (`focus: [{at, box}]`, seconds from the
clip's start, boxes in recording pixels), read them in the scenes source as a chaptered
recording's are, and centre the 9:16 window on the current mark, eased between marks and
held inside the frame. With no marks, the centre stays.

**Done when** a vertical cut of a scene with focus marks keeps the clicked control in
frame, a scene without marks is cut as today, and marketing's Shio scene recorder passes
`mark` to the driver.

## Block E — The site (urdido's front door for a product manager)
