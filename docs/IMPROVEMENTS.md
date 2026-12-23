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

## Block E — The site (urdido's front door for a product manager)
