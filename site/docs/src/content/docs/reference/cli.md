---
title: Commands
description: Every urdido command, what it does, the arguments it needs first, and the guide that uses it.
sidebar:
  order: 2
---

`urdido <command> --help` says what a command takes. A command that writes or spends
something plans first and acts only when told to (`--execute`, `--authorize-take`).

## Build and check

| Command | What it does | Read |
|---|---|---|
| `urdido check <video.toml>` | Checks the declaration without building; `--reference` and `--schema` print the reference and the JSON Schema | [Declare and build](/urdido/docs/guides/declare-and-build/#2-check-it) |
| `urdido build <video.toml> --language <l>` | Builds the video, a chapter (`--cut chapter:2`), a cut, every cut (`--cut all`) or its plan (`--plan`); `--vertical` for the vertical cut, `--project` for a DaVinci Resolve project | [Declare and build](/urdido/docs/guides/declare-and-build/#5-build) |
| `urdido expand <template> <items> --out <folder>` | Expands a series template over a data file of items | [Declare and build](/urdido/docs/guides/declare-and-build/#a-series-of-one-structure) |
| `urdido storyboard {inspect,assign-ids,edit} <file>` | Inspects a storyboard, or edits its beats atomically by persistent beat ids | [Source kinds](/urdido/docs/concepts/source-kinds/#illustrated) |
| `urdido export` | Hands a plan's timeline to DaVinci Resolve | [Extras and tools](/urdido/docs/reference/extras/#programs) |

## Narration

| Command | What it does | Read |
|---|---|---|
| `urdido prepare <video.toml> --language <l>` | Plans, buys, retakes and approves the narration's takes | [Narrate a video](/urdido/docs/guides/narration/) |
| `urdido words <video.toml> --language <l>` | Transcribes the takes' word times | [Narrate a video](/urdido/docs/guides/narration/#3-hear-them-back) |
| `urdido spell <video.toml> --language <l> --name <name> --try <spelling>` | Reads spellings of a name aloud and says which the transcriber hears right | [Narrate a video](/urdido/docs/guides/narration/#try-spellings-before-you-choose-one) |
| `urdido takes [--days <n>] [--video <name>]` | Says why takes were bought again, from their log | [Narrate a video](/urdido/docs/guides/narration/#see-why-takes-were-bought-again) |
| `urdido voice <video.toml> --language <l>` | Writes a page to review the cut's voice, sentence by sentence | [Narrate a video](/urdido/docs/guides/narration/#5-review-the-voice-on-one-page) |
| `urdido claims {inspect,report,review} <video.toml> --language <l>` | Inspects, reports and reviews the narration's claims against their evidence | [What urdido checks](/urdido/docs/concepts/checks/) |

## Footage and scenes

| Command | What it does | Read |
|---|---|---|
| `urdido record <video.toml>` | Runs the declared `[[record.step]]` commands in order | [Record scenes](/urdido/docs/guides/record-scenes/) |
| `urdido terminal <video.toml>` | Runs a terminal scene's commands for real | [Record scenes](/urdido/docs/guides/record-scenes/#film-a-terminal-session) |
| `urdido page <video.toml>` | Films a page with its quoted sentences highlighted | [Record scenes](/urdido/docs/guides/record-scenes/#film-a-quoted-page) |
| `urdido instance <action> <video.toml> <name>` | Starts, resets and stops a product instance | [Record scenes](/urdido/docs/guides/record-scenes/#start-a-clean-product-instance) |
| `urdido footage <file> [--describe] [--end <s\|none>]` | Indexes a clip's shot cuts, black and still stretches and closing card; `--describe` adds what each shot shows, `--end` confirms the card | [Record scenes](/urdido/docs/guides/record-scenes/#index-a-footage-clip) |
| `urdido library` | Imports and reviews footage candidates, with their rights | [Source kinds](/urdido/docs/concepts/source-kinds/) |

## Publish and measure

| Command | What it does | Read |
|---|---|---|
| `urdido thumbnail <video.toml> --language <l>` | Draws the thumbnail and checks it with its title | [Publish](/urdido/docs/guides/publish/#the-thumbnail-and-its-title) |
| `urdido shorts <video.toml> --language <l>` | Cuts Shorts from a built video | [Publish](/urdido/docs/guides/publish/#the-shorts) |
| `urdido upload <video.toml> --language <l>` | Sends a built cut to YouTube with its captions, scheduled with `--publish-at`; `--sync`, `--retitle` and `--retire` work on one already up | [Publish](/urdido/docs/guides/publish/#upload) |
| `urdido review <file.mp4> [--with <inputs.json>]` | Runs the finished-cut checks on an MP4 another tool rendered | [What urdido checks](/urdido/docs/concepts/checks/#a-cut-rendered-elsewhere) |
| `urdido publish transcript --declaration <publish.json>` | Writes the transcript where it is published | [Publish](/urdido/docs/guides/publish/) |
| `urdido retention <studio.csv>` | Names where a published video's viewers leave | [Publish](/urdido/docs/guides/publish/#read-the-curve) |
| `urdido funnel <content.csv>` | Names the first broken link of each video's funnel | [Publish](/urdido/docs/guides/publish/#read-the-curve) |
