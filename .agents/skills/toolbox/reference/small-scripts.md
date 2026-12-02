# Smaller scripts

prunelib, wallready, cybermod, mergemanga, downscalevid, autosub, compressvid.

## prunelib

Deletes files the user *picked*, not files it produced, so everything it removes is listed and
confirmed first. Trashes by default; `-p/--permanent` asks the user to type the item count, not
a y/n keypress.

- **Sidecars** must be named after the video (`stem.` / `stem-` prefix) **and** be a
  metadata/artwork/subtitle type (`core.is_leftover`), so an unrelated `Movie.zip` never rides
  along. Each sidecar belongs to the video with the *longest* matching stem, which keeps
  `Show S01E01-E02.nfo` from going with `Show S01E01.mkv`.
- **Folders** are swept only when what's left is leftover-type content, walking upward, never
  removing the scan root.
- **History** (`.prunelib-history.json` in the working directory) records files *shown and
  kept*, keyed by root-relative POSIX path with size + mtime, so a changed file (a clipvault
  re-encode in place) is suggested again. Written only on a normal finish (`q`/EOF): Ctrl+C means
  "didn't really review these".
- **Skipped folders:** dot-folders and NAS recycle bins/snapshots (`#recycle`, `@Recycle`,
  `$RECYCLE.BIN`, …). Trashing on a Synology SMB share lands files in `#recycle`, which would
  otherwise be offered straight back.
- **Prompt** is line-based (`1 3 5-7`, `o 3`, `d`, `q`), not a raw-keypress cursor UI: raw key
  handling is unreliable under Git Bash/mintty, and a typed multi-select needs no dependency.

## wallready

- **The lone positional** is a directory *or* a rename prefix (`cli.looks_like_path()`): an
  existing folder, `.`/`..`, a leading `~` or a path separator means folder; anything else is a
  prefix. So `wallready ~/Pictures/walls` and `wallready "arc raiders"` both work, and a
  mistyped *path* still dies as a missing directory instead of becoming a prefix.
  `-p/--prefix` is the unambiguous form.
- **Renaming** (`core.extract_id`) finds a download's id *structurally*: a run of 4+ digits, or
  a 5+ character mix of letters and digits, rather than a list of site names. That drops
  `wallhaven` from `wallhaven-e204cm` with no list to maintain, and is why resolution tokens
  (`1920x1080`, `4k`, `1080p`) and word-plus-number names (`wallpaper2`) need explicit
  exclusions. Keeping the source id makes a re-run idempotent: `arc-raiders-e204cm` parses back
  to `e204cm`, so prefixes don't stack.
- **Collisions** get `-2`/`-3` from `cli.reserve_name()`, which treats a file's own current name
  as free so a re-run doesn't renumber everything.

## cybermod

- Game directory: `-g/--game-dir` → `CYBERMOD_GAME_DIR` → hardcoded default (the repo-wide
  flag → env var → default pattern).
- `InstallStatus` (IntEnum `SUCCESS`/`FAILED`/`SKIPPED`) and `ModRoot` (dataclass `kind` +
  `path`) are typed returns. Extend mod detection with typed values like these, not magic return
  codes or string sentinels (`"LOOSE_ARCHIVE:$dir"`).

## mergemanga

Builds CBZ volumes with stdlib `zipfile` (`ZIP_STORED`, no compression), never `7z`: CBZ is a
zip. Its volume map is package data (`data/volume_map.json`).

## downscalevid

Writes through `_common/output.py` like cutvid/flipvid, but its overwrite flag is
`-o/--overwrite` because `-f/--force` means "allow upscaling"; `check_output_path(..., flag=...)`
names the right flag in the error.

## autosub

Runs the installed `addsub` command (`subprocess.run(["addsub", "-u", ...])`) rather than
importing `toolboxcli.addsub`, keeping each script independently invocable.

## compressvid

Its bespoke rich UI (Panels, Tables, live per-file Progress tasks driven by parsed HandBrake
output) stays in its own `cli.py`. Only cross-script pieces (trash, byte formatting, the Progress
factories, `handbrake.py`) belong in `_common`.
