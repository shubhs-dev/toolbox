# Toolbox

CLI tools for media processing, file organisation and game modding, written in Python and
installed as one package with [uv](https://docs.astral.sh/uv/). Every command becomes a real
executable on your PATH, identically on macOS and Windows (Git Bash).

The video library app that used to live here as `vidlib` is now
[clipvault](https://github.com/shubhs-dev/clipvault), which depends on this package.

## Scripts

| Script | Description |
|--------|-------------|
| `addsub` | Merge a subtitle file into a video (soft-mux or hard-burn) via ffmpeg |
| `autosub` | Auto-match subtitle files to videos by episode code, then run `addsub` |
| `check-deps` | Scan subdirectories for specific npm package versions |
| `compressvid` | Watch a folder for videos and transcode them with HandBrake; keeps the smaller copy |
| `concatvid` | Join videos end to end with ffmpeg — ones you list, or numbered parts found in a folder (stream-copy, re-encoding only mismatched parts) |
| `convertimg` | Batch-convert all images in the current folder to a target format via ImageMagick |
| `cutvid` | Trim a video to a start/end time using ffmpeg (stream-copy or re-encode) |
| `cybermod` | Extract and install Cyberpunk 2077 mods from zip/rar/7z archives |
| `downscalevid` | Reduce a video's resolution using ffmpeg, GPU-accelerated when available (never upscales) |
| `finddupes` | Find duplicate filenames across a directory tree |
| `flatten` | Move all files from subdirectories up into the current directory |
| `flipvid` | Flip a video horizontally or vertically using ffmpeg |
| `jellyname` | Rename and organize media files into a Jellyfin-compatible folder structure |
| `kavitaname` | Rename manga/manhwa/book files for Kavita server compatibility |
| `mergemanga` | Merge individual One Piece chapter CBZ files into volume CBZ files with metadata |
| `prunelib` | Review the biggest, oldest or least-watched videos in a library and delete the ones you pick |
| `sortmedia` | Move video files into folders based on the camelCase type tag in each filename |
| `toolbox` | List all scripts in this repo with a brief description, or show one command's examples (`toolbox NAME`) |
| `wallready` | Prepare a folder of images for wallpaper use: JPG, downscaled and centre-cropped to 4K |

`toolbox NAME` shows a command's description and examples; `NAME --help` lists every option.

## Installation

### Prerequisites

- **[uv](https://docs.astral.sh/uv/)** installs every command as an executable on your PATH,
  running on a Python that uv downloads and manages itself, so you don't need Python installed
  and a system Python upgrade can't break the install.
- External tools, only for the commands you use:

| Tool | Required by |
|------|-------------|
| `ffmpeg` | `addsub`, `concatvid`, `cutvid`, `downscalevid`, `flipvid` |
| `ffprobe` (ships with ffmpeg) | `concatvid`, `cutvid`, `downscalevid`, `flipvid`, `jellyname` |
| `HandBrakeCLI` | `compressvid` |
| `magick` (ImageMagick 7) | `convertimg`, `wallready` |
| `7z` (7-Zip) | `cybermod` |
| `addsub` (on PATH) | `autosub` |

### macOS

```bash
brew install uv
uv tool update-shell      # puts ~/.local/bin on your PATH; restart the shell afterwards
```

### Windows (Git Bash)

```bash
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

(`winget install astral-sh.uv` works too.) The installer adds `~/.local/bin`, where `uv` and
the toolbox commands live, to your PATH; restart Git Bash to pick that up. If a later
`uv tool install` warns that the folder isn't on your PATH, run `uv tool update-shell` and
restart again.

### Install

```bash
git clone git@github.com:shubhs-dev/toolbox.git
cd toolbox
uv tool install --managed-python -e .
```

`--managed-python` makes uv use its own Python (downloaded the first time), never the system's.

### Upgrading

The install is editable (`-e`), so `git pull` is enough: changes under `src/toolboxcli/` take
effect immediately. When `pyproject.toml` changes (a new dependency or script), re-run:

```bash
uv tool install --managed-python -e . --reinstall
```

### Uninstall

```bash
uv tool uninstall shubhs-toolbox
```

## Notes by command

What `--help` doesn't cover: setup outside the command, and what gets trashed or kept.

### compressvid

Presets are HandBrake preset exports in `src/toolboxcli/compressvid/data/handbrake-presets/`:
`hw-1080` (default) and `hw-720`, hardware-accelerated H.265, shared with clipvault. To add
one, export it from HandBrake as JSON; its file name without `.json` is the name for `-p`.
`-P DIR` replaces the bundled set with your own folder, so copy the bundled files there first.

### concatvid, downscalevid

Set `CONCATVID_GPU` / `DOWNSCALEVID_GPU` to `auto`, `nvidia`, `amd`, `apple` or `cpu` to pick
the encoder without passing `-g` each time. Originals are trashed (never deleted outright),
and an existing output is never overwritten without `-f` / `-o`.

### cybermod

Set `CYBERMOD_GAME_DIR` in your shell profile to your Cyberpunk 2077 folder. Without it or
`-g`, a default Steam path on `D:` is used.

### kavitaname and mergemanga

`mergemanga` bundles a volume map for One Piece volumes 1-115
([`volume_map.json`](src/toolboxcli/mergemanga/data/volume_map.json)). `kavitaname -m` takes
that JSON format (`[{"volume": 1, "start": 1, "end": 8, "title": "..."}, ...]`) or the older
pipe-delimited one (`vol|first_chapter|last_chapter|Title`, with `#` comments), auto-detected.
The map only fills a gap: a volume stated in the filename or `ComicInfo.xml` wins.

### prunelib

Deleting a video also deletes its sidecars (subtitles, `.nfo`, artwork, `.trickplay`). It goes
to the Recycle Bin/Trash unless `-p`, so empty that to free space. Reviewed files are recorded
in `.prunelib-history.json` in the directory you ran it from. `stale` relies on last-access
times, which Windows disables on large NTFS volumes.

### wallready, convertimg

Both need ImageMagick 7 (`magick`). `wallready` never upscales: images too small go to
`too-small/`, portraits to `portrait/`, both untouched.

## Development

The install is editable, so source edits take effect without reinstalling. To run from the
project's venv:

```bash
uv run python -m toolboxcli.finddupes.cli --help
uv run ruff check src tests && uv run pyright && uv run pytest
```

Shared code lives in `src/toolboxcli/_common/`. See [AGENTS.md](AGENTS.md) for the
architecture and conventions.

## License

[MIT](LICENSE)
