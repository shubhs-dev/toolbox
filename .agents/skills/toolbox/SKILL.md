---
name: toolbox
description: Design notes, conventions and gotchas for the toolbox repo's CLI commands (compressvid, concatvid, downscalevid, jellyname, kavitaname, prunelib, wallready, cybermod, vidlib and the rest) and their shared `_common` modules. Load this when changing a toolbox command's behaviour, its encoding, naming or file-handling logic, its HandBrake presets or ffmpeg arguments, or anything in vidlib (pipeline, database, downloads, web page, library, review).
---

# toolbox

Repo-wide rules (commands, CI, types, tests, layout, git workflow) are in the root
`AGENTS.md`. This skill holds the per-script design decisions behind them: read the reference
file for the area you're changing before you change it.

## Reference files — read on demand, not upfront

|File|Read it when|
|---|---|
|**`reference/gotchas.md`**|**Before touching encoding, audio, concatenation, trashing/moving files, subprocesses or vidlib's library disk.** Numbered landmines|
|`reference/media-encoding.md`|HandBrake presets and their audio settings, `_common/encoders.py` GPU probing, bit depth, `detached_kwargs`, `_common/output.py` / `streams.py`|
|`reference/concatvid.md`|concatvid: the normalization plan, explicit maps, the length check, its two modes|
|`reference/naming-parsers.md`|jellyname or kavitaname: tokenize-then-classify, the Kavita round trip, fixtures|
|`reference/small-scripts.md`|prunelib, wallready, cybermod, mergemanga, downscalevid, autosub, compressvid's UI|
|`reference/vidlib/pipeline.md`|vidlib's shape (one process, localhost), the encode/sort loop, filename tags, encoder choice, bit depth, subtitles, `-A`, queries, `PipelineStatus`|
|`reference/vidlib/db.md`|`.vidlib.db`: match keys, schema versions and migrations, `sync_library`, `_incoming/`, `.vidlib-ignore`|
|`reference/vidlib/naming-and-parts.md`|Turning a page title into `People - Title - Collection`; finding and merging parts|
|`reference/vidlib/downloads.md`|`fetcher.py` (yt-dlp + aria2c) and `downloads.py` (the queue, `move_file`, download-only mode)|
|`reference/vidlib/web.md`|`server.py` (Host/Origin/JSON checks, SSE, port fallback), the page, `LibraryLock`|
|`reference/vidlib/library-review.md`|The Library and Review tabs, thumbnails and filmstrips (`index.py`), content fingerprints|

`reference/vidlib/` is kept together so it can move whole to vidlib's own repo.

## The 30-second model

```
pyproject [project.scripts] ──► toolboxcli/<name>/cli.py:main()   argparse; docstring = --help
                                   ├─► <name>/core.py              pure logic, pyright strict, no I/O
                                   ├─► toolboxcli/_common/*        console, trash, output, streams, prompts, progress
                                   └─► subprocess: ffmpeg, ffprobe, HandBrakeCLI, magick, 7z, yt-dlp, aria2c
                                       (checked first with require_tool())
vidlib = one long-running process: encode pipeline (main thread) + 127.0.0.1 web page (server threads)
         + yt-dlp workers, sharing one SQLite library database (.vidlib.db) in the library root
```

Every script is standalone: one script calls another only as a subprocess (`autosub` runs
`addsub`, vidlib runs `python -m toolboxcli.concatvid.cli`), never by importing its internals.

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
