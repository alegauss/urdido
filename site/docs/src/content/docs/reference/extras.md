---
title: Extras and tools
description: urdido's optional installs, what each is for and what else it needs, and the programs some commands look for.
sidebar:
  order: 3
---

The base install needs only `opentimelineio`. Everything heavier is an extra, and code
that needs a missing one stops with the `pip install` that fixes it.

| Extra | Install | Needed for | Also needs |
| --- | --- | --- | --- |
| `cards` | `pip install urdido[cards]` | Cards, the brand mark, site screens and thumbnail layouts, drawn with Playwright; font coverage checks | Playwright's Chromium: `python -m playwright install chromium`, or `[cards] channel = "msedge"` for an installed Edge |
| `narration` | `pip install urdido[narration]` | Buying takes and transcribing their word times | An ElevenLabs key in `ELEVENLABS_API_KEY` |
| `polyweave` | `pip install urdido[polyweave]` | Voice takes, stock footage, web capture, Shorts safe areas and measured bounds | A `polyweave.toml` in the project, with its services and prices |
| `prosody` | `pip install urdido[prosody]` | The prosody check's 16 kHz pitch track, a frame every 10 ms, with numpy; without it the check reads 8 kHz | |
| `shorts` | `pip install urdido[shorts]` | The background of `urdido shorts` | |
| `youtube` | `pip install urdido[youtube]` | `urdido upload --execute`: the cut, thumbnail, captions and playlist sent to YouTube | An OAuth client (`client_secret.json`) in a folder outside the repository, named by `[upload] credentials` |

Several install together (`pip install "urdido[cards,narration]"`). From a clone, the
same extras install with `pip install -e .[<extra>]`.

## Programs

Every build needs **ffmpeg** and **ffprobe** on the PATH. Some steps need a program
rather than a package, and say so by name when it is missing:

- **Node.js** for the JavaScript recording helpers (`@alegauss/urdido-record`), which
  record and replay sessions; the build itself does not need it.
- **Docker** for `urdido instance`, which starts the product instance a recording runs
  against.
- **DaVinci Resolve** to open the project `urdido build --project` exports.
