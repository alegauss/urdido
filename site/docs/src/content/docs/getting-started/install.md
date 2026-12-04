---
title: Install urdido
description: Install urdido from PyPI, add the extras a step needs, and find the programs some commands look for.
sidebar:
  order: 2
---

urdido runs on Windows, macOS and Linux. The base install needs only Python and
`opentimelineio`; heavier parts are extras you add when a step needs them.

## Before you start

- Python 3.12 or newer.
- ffmpeg and ffprobe on your PATH. Every build needs them.

## Install from PyPI

```sh
pip install urdido
urdido --version
```

To work on urdido itself, install it from a clone instead: `git clone
https://github.com/alegauss/urdido`, then `pip install -e .` inside it.

## Add an extra

A command that needs a missing extra stops and names the `pip install` that fixes it, so
you can add each one when you reach it:

```sh
pip install "urdido[cards,narration]"
```

[Extras and tools](/urdido/docs/reference/extras/) lists every extra, what it is for and
what else it needs (a browser for the cards, a key for narration, an OAuth client for
YouTube).

## Programs some steps need

DaVinci Resolve, Docker and Node.js are programs, not Python packages. The commands that
use them look for the program and stop by name when it is missing; the build itself
needs none of them.

## Use it from a coding agent

The repository ships a Claude Code skill, `skills/urdido/SKILL.md`, that writes the
declaration, checks it and builds it in the order this documentation describes. Copy the
`skills/urdido` folder from [the repository](https://github.com/alegauss/urdido) into
`~/.claude/skills/` and ask for the video in plain words.
