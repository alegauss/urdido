# urdido

urdido builds a narrated video from a declaration: the timeline, the cuts, the mix,
the cards, the captions and the export. The site, for whoever decides whether a team
adopts it, is [alegauss.com/urdido](https://alegauss.com/urdido/); its source is
[`site/`](site/README.md).

The documentation is at [alegauss.com/urdido/docs](https://alegauss.com/urdido/docs/)
(its source is [`site/docs/`](site/docs/src/content/docs/)):

- [Build a first video](https://alegauss.com/urdido/docs/getting-started/first-video/),
  with nothing bought or recorded.
- [The declaration](https://alegauss.com/urdido/docs/reference/declaration/): every key a
  `video.toml` takes, generated into [`docs/specs/declaration.md`](docs/specs/declaration.md).
- [Source kinds](https://alegauss.com/urdido/docs/concepts/source-kinds/),
  [what urdido checks](https://alegauss.com/urdido/docs/concepts/checks/) and
  [the extras and their tools](https://alegauss.com/urdido/docs/reference/extras/).
- [The module reference](docs/video-maker.md), for working on urdido itself.

## Install

urdido is on [PyPI](https://pypi.org/project/urdido/):

```
pip install urdido
urdido --version
```

Python 3.12 or newer, and ffmpeg on the PATH. The base install needs only
`opentimelineio`. Heavier parts are extras, added the same way
(`pip install "urdido[cards,narration]"`), and code that needs a missing one stops with
the `pip install` that fixes it:

| Extra       | Brings                                      | For                          |
| ----------- | ------------------------------------------- | ---------------------------- |
| `cards`     | playwright, fonttools                       | title cards and thumbnails   |
| `narration` | requests                                    | buying narration takes       |
| `polyweave` | polyweave-gamekit                           | the polyweave operations     |
| `shorts`    | pillow                                      | `urdido shorts` backgrounds  |
| `youtube`   | google-api-python-client, google-auth-oauthlib | `urdido upload`           |
| `test`      | pytest, pillow, ruff, requests              | the suite and the lint       |

To work on urdido itself, install it from a clone instead:
`pip install -e .[test]` (see [Develop](#develop)).

DaVinci Resolve and Docker are programs rather than Python packages, so the commands
that use them look for the program and stop by name when it is missing.

## From Python

The commands are also three calls, with the options by keyword:

```python
import urdido

problems = urdido.check("promo/video.toml")  # [] when the declaration passes
project = urdido.load("promo/video.toml", "en")  # .decl, .roots, .out, .load()
urdido.make("promo/video.toml", "en", plan=True, progress="off")  # 0 when it passed
```

`make` takes the options `urdido build` takes (`cut="chapter:2"`, `vertical`,
`revision`, ...) and refuses an unknown one by name. A refused build raises
`urdido.UrdidoError` (`Refused`, `DeclarationError`, `MissingTool`); the library never
exits.

## Develop

```
ruff check .
pytest
```

The plan lives in `docs/ROADMAP.md`, which [roadkeep](https://github.com/alegauss/roadkeep)
maintains.
