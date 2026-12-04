---
title: Build a first video
description: Build urdido's example video from generated media, with nothing bought or recorded, and see the whole build before you write a video of your own.
sidebar:
  order: 1
---

In this tutorial you build `examples/first-video`: two lines of narration over footage,
with a title, a closing card and captions. Nothing is bought or recorded. The media is
generated with ffmpeg, so you see the whole build before you write a video of your own.

## What you need

- Python 3.12 or newer.
- ffmpeg and ffprobe on your PATH.
- A clone of the repository, which holds the example:

```sh
git clone https://github.com/alegauss/urdido
cd urdido
```

## 1. Install urdido

```sh
pip install urdido
```

## 2. Make the example's media

urdido never keeps media in git, so the example makes its own: a tone in place of each
narration take, and a test pattern in place of the footage.

```sh
python examples/first-video/make_media.py
```

This writes `narration/en/intro.mp3`, `narration/en/outro.mp3` and
`footage/src/pattern.mp4` inside `examples/first-video/`.

## 3. Check the declaration

```sh
urdido check examples/first-video/video.toml
```

It prints `passes`. A misspelled key would be named here, with the nearest valid one.

## 4. Build it

```sh
urdido build examples/first-video/video.toml --language en
```

The build writes into `examples/first-video/video/`:

- `first-video.en.mp4`, the video;
- `first-video.en.srt`, its captions;
- `first-video.en.qa.json`, what the final check measured.

## What the declaration says

`video.toml` names the video and its language, says it is an explainer (narration over
shots), and points at three things:

- `script.json`: each line of narration, by take (`intro`, chapters, `outro`);
- `shots.json`: what plays under each take, by source and start second;
- `narration/`: the takes, one folder per language.

## Next steps

To make it your own, change the lines in `script.json`, buy real takes (see
[Narrate a video](/urdido/docs/guides/narration/)), and put your footage under
`footage/src/`.

- [Declare and build a video](/urdido/docs/guides/declare-and-build/) gives the order of work.
- [The declaration](/urdido/docs/reference/declaration/) lists every key.
- [Source kinds](/urdido/docs/concepts/source-kinds/) explains the other kinds of video.
