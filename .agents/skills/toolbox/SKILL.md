---
name: toolbox
description: Design notes, conventions and gotchas for the toolbox repo's CLI commands (compressvid, concatvid, downscalevid, jellyname, kavitaname, prunelib, wallready, cybermod and the rest) and their shared `_common` modules. Load this when changing a toolbox command's behaviour, its encoding, naming or file-handling logic, or its HandBrake presets or ffmpeg arguments.
---

# toolbox

Repo-wide rules (commands, CI, types, tests, layout, git workflow) are in the root
`AGENTS.md`. This skill holds the per-script design decisions behind them: read the reference
file for the area you're changing before you change it.

## Reference files — read on demand, not upfront

|File|Read it when|
|---|---|
|**`reference/gotchas.md`**|**Before touching encoding, audio, concatenation, trashing/moving files or subprocesses.** Numbered landmines|
|`reference/media-encoding.md`|HandBrake presets and their audio settings, `_common/encoders.py` GPU probing, bit depth, `detached_kwargs`, `_common/output.py` / `streams.py`|
|`reference/concatvid.md`|concatvid: the normalization plan, explicit maps, the length check, its two modes|
|`reference/naming-parsers.md`|jellyname or kavitaname: tokenize-then-classify, the Kavita round trip, fixtures|
|`reference/small-scripts.md`|prunelib, wallready, cybermod, mergemanga, downscalevid, autosub, compressvid's UI|

The video library app (formerly `vidlib`) has its own repo with its own skill:
[clipvault](https://github.com/shubhs-dev/clipvault). It depends on this package's `_common`,
`concatvid` and HandBrake presets (see the root `AGENTS.md`).

## The 30-second model

```
pyproject [project.scripts] ──► toolboxcli/<name>/cli.py:main()   argparse; docstring = --help
                                   ├─► <name>/core.py              pure logic, pyright strict, no I/O
                                   ├─► toolboxcli/_common/*        console, trash, output, streams, prompts, progress
                                   └─► subprocess: ffmpeg, ffprobe, HandBrakeCLI, magick, 7z
                                       (checked first with require_tool())
```

Every script is standalone: one script calls another only as a subprocess (`autosub` runs
`addsub`, clipvault runs `python -m toolboxcli.concatvid.cli`), never by importing its internals.

## Non-negotiables

- **Trash, never delete.** Removal goes through `_common.trash.move_to_trash`. One-input-one-output
  scripts write through `_common/output.py` (refuse to overwrite the input however it's spelled,
  refuse an existing output without the force flag, replace only after success).
- **The module docstring is `--help`.** Keep it accurate; every flag has a short and a long form.
- **No new third-party dependencies.** Base deps are `rich` and `send2trash`; argparse for CLIs;
  the single-keypress prompt is hand-rolled (`termios`/`tty`/`msvcrt`). External binaries stay
  subprocesses, never pure-Python replacements (no Pillow for `convertimg`, no rarfile for
  `cybermod`). The one exception, `mergemanga`'s stdlib `zipfile` in place of `7z`, works because
  CBZ already is a zip.
- **External tools are checked with `require_tool()`** before use, never assumed present.
- **Configurable paths follow flag → env var → default** (e.g. `-g/--game-dir` →
  `CYBERMOD_GAME_DIR` → default): an installed package's constant can't be edited by the user.
- **Package data through `importlib.resources`,** never `__file__`.
- **Reuse `_common`;** extract into it rather than duplicating across two scripts. Output goes
  through `_common.console`, never raw `print()`/ANSI.
