# Gotchas — read before touching encoding, audio, concatenation, file moves or vidlib's disk

Ordered roughly by blast radius: losing user files first. Sections are never renumbered (other
docs cite `§N`); add new ones at the end.

## 1. ffmpeg's concat demuxer exits 0 on a bad part

When it can't open a part, or a part is truncated but its header still claims the full length,
the concat **exits 0** and the output just stops early. concatvid (and so vidlib's merges)
trashes the parts only after checking the output's duration against the sum of the parts'.
Never trust the exit code alone before removing inputs. → `concatvid.md`

## 2. `ffmpeg -y` truncates its input when the output is the same file

Comparing `Path` objects misses absolute vs relative, symlinks and case-insensitive filesystems.
One-input-one-output scripts go through `_common/output.py` (`is_same_file`,
`check_output_path`, `atomic_output`). → `media-encoding.md`

## 3. vidlib's library disk can be unplugged at any time

- Nothing may create a missing target's parents: a stray folder at the mount point makes macOS
  mount the real disk under another name ("Name 1"). Downloads and merges create only
  `_incoming/` and their own folder, never with `parents=True`, so a missing target fails the job.
  ⚠️ `_finish` (`root / trip`) and the thumbnail cache (`.vidlib-cache/thumbs/`) do use
  `parents=True` and rely on the root check below having just passed.
- The loop checks `root.is_dir()` before each poll and doesn't sync a missing root, which would
  otherwise mark every video `missing`. The indexer skips a pass while the disk is gone.
→ `vidlib/pipeline.md`, `vidlib/db.md`

## 4. A name match isn't always the same video

Duplicate detection by match key would let an "upgrade" trash an unrelated video with the same
name: `resolve_duplicate` parks it instead when the fingerprints say the pictures differ
(`core.DIFFERENT`). And `review` is in `DONE_STATUSES`: a `downgrade` kept from Review before any
encode must lose its row, or the pipeline files the raw source unencoded.
→ `vidlib/library-review.md`

## 5. Every library walk must prune `_incoming/`

`sync_library` records any unknown file in a subfolder as already compressed, so a
half-downloaded file (or an unverified merge) walked into would never be encoded. Same for
`.vidlib-ignore` folders. → `vidlib/db.md`

## 6. `AudioBitrate: 0` is not "auto"

In a HandBrake preset it yields roughly 30 kbps AAC on real (incompressible) content:
catastrophic for PCM camcorder audio. Always set an explicit bitrate (the presets use 160).
⚠️ Sine-wave test signals compress so well that the bug looks like a plausible bitrate: verify
audio changes with `anoisesrc` and `ffprobe`, never `sine`. → `media-encoding.md`

## 7. Tracks are dropped silently in three places

|Where|Default|Fix|
|---|---|---|
|ffmpeg without `-map`|One track per type|`_common/streams.keep_all_streams_args`|
|ffmpeg concat demuxer|One track per type, layout from the first part|`-map 0:V -map 0:a? -map 0:s?` + track-layout normalization|
|HandBrake `AudioTrackSelectionBehavior: "first"`|First audio track only|The presets use `all`|

## 8. `ffmpeg -encoders` lists encoders the hardware can't run

It lists what the build was compiled with. `_common/encoders.py` probes with a one-frame encode
using the exact args; a wrong rate-control flag fails that probe and silently demotes the script
to CPU, so verify encoder changes on real hardware. (`HandBrakeCLI --help`, by contrast, omits
hardware encoders it can't use.) → `media-encoding.md`

## 9. VideoToolbox's quality scale is inverted

0–100, higher is better. vidlib remaps the presets' CQ 25; passed straight through it gives
near-worst quality. → `vidlib/pipeline.md`

## 10. Detached children don't see Ctrl+C, and their children survive them

Children started with `detached_kwargs()` must be terminated by the caller on
`KeyboardInterrupt`. Terminating yt-dlp alone leaves aria2c (its child) downloading: use
`terminate_tree()`. A thread pool waiting on a slow child blocks interpreter exit, so shutdown
waits are bounded (`STOP_GRACE`). → `media-encoding.md`, `vidlib/downloads.md`

## 11. 8-bit pixel formats with digits in their names

`yuv410p`/`yuv411p` aren't high bit depth: depth needs the `le`/`be` suffix, and
`p010`/`p012`/`p016` are special-cased. `bits_per_raw_sample` is often `N/A` for HEVC.
→ `media-encoding.md`

## 12. vidlib matches hand renames by size + mtime

Every pipeline write goes through `record()`, which re-reads both from disk, and a sync refreshes
them when a disk copy rounds mtimes (HFS+ whole seconds, exFAT 10 ms). A stale value breaks the
next rename match and the file is re-encoded as new. → `vidlib/db.md`

## 13. `__file__` points into site-packages once installed

Package data goes through `importlib.resources.files(...)` and `[tool.setuptools.package-data]`.

## 14. kavitaname's tests don't run Kavita's regexes

They re-parse output through kavitaname's own parser. A change to the output vocabulary needs
checking against Kavita's `MangaVolumeRegex`/`MangaChapterRegex`. → `naming-parsers.md`

## 15. `ruff format` would wreck the subprocess argument lists

It explodes the paired layout (`"-o", template,` on one line). ruff is used as a linter only.
