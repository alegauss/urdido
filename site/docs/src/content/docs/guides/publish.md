---
title: Publish a video
description: Check the thumbnail and title, cut the Shorts, declare the end screen, upload to YouTube, and read where viewers leave.
sidebar:
  order: 4
---

After the build, urdido draws and checks what goes out with the video, sends it, and
reads back how it did.

## The thumbnail and its title

```sh
urdido thumbnail video.toml --language en --check
```

It checks the title and the thumbnail as a pair: a title over 60 characters, with no
number, name or date, more than two words in capitals or an empty superlative, or a
thumbnail that repeats a word of the title, is refused.

## The Shorts

```sh
urdido shorts video.toml --language en
```

It cuts the Shorts the `[shorts]` table declares. A Short over a minute, a title over 60
characters or the wrong number of hashtags is refused; one outside 20 to 55 seconds is
advised.

- `urdido shorts --measure <file.mp4>` holds a Short any tool made to the same bounds
  (length, loudness, true peak, frozen end).
- A video urdido did not build is cut too: `[shorts] video` and `transcript` (its word
  times), and each `[[shorts.cut]]` a `start` and `length` instead of `takes`.

A `[shorts]` table declares one cutter: `declaration` alone (the scenes selection, built
with `urdido build --cut short:<c>`) or the `urdido shorts` keys, never both.

## The end screen

`[endscreen]` declares `next` (the video that continues the subject), `seconds` (5 to 20)
and up to two `cards`, each at a second or at `"drop:1"`, before the largest drop of the
retention report `[endscreen] retention` names. The build writes
`<name>.<language>.endscreen.json` beside the description, for YouTube Studio.

## Upload

```sh
urdido upload video.toml --language en
```

It lists what it would send to YouTube (the cut, the thumbnail, each caption track, the
playlist) and the quota it spends. It sends only with `--execute`, once per cut. It needs
the `youtube` extra and an OAuth client kept in a folder outside the repository.

## Read the curve

```sh
urdido retention studio.csv --captions cut.srt --plan plan.json
```

It names each drop in the audience retention curve with the sentence heard at that
second. For a variant, add `--video video.toml --out report.json`, and `--against` an
earlier report to compare the two cuts.

```sh
urdido funnel content.csv --traffic sources.csv
```

It names each video's first broken link: impressions, click-through, average viewed or
subscribers per view.
