# Media encoding: HandBrake, ffmpeg encoders, output files

Shared by compressvid, vidlib, downscalevid, concatvid, cutvid and flipvid. vidlib's own
encoder choice (HandBrake backends, bit depth) is in `vidlib/pipeline.md`.

## Output files (`_common/output.py`, `_common/streams.py`)

- `check_output_path` refuses to write over the input however its path is spelled. Comparing
  `Path` objects misses absolute vs relative, symlinks and case-insensitive filesystems, and
  `ffmpeg -y` then truncates the input. It also refuses an existing output without the force
  flag; `flag=` names the script's flag in the message (downscalevid's is `-o/--overwrite`).
- `atomic_output` writes through a temp file that replaces the destination (old one to the
  Trash) only once the tool succeeded.
- `keep_all_streams_args` emits explicit `-map`s for every video/audio/subtitle track (plus
  attachments for MKV), converting or dropping subtitles the output container can't hold.
  ⚠️ Without explicit maps ffmpeg keeps one track per type and silently drops the rest.

## Detached children (`_common/tooling.py`)

`detached_kwargs()` cuts a child off from the terminal: no stdin; POSIX a new session; Windows
`CREATE_NO_WINDOW`. Piping stdout/stderr is not enough: HandBrake's bundled libdvdread writes
`libdvdread: Can't open file VIDEO_TS.IFO.` straight to the terminal for every input.
Used by `handbrake.py`, `ffprobe.py`, prunelib and vidlib.

⚠️ A detached child doesn't get the terminal's Ctrl+C: anything that `Popen().wait()`s on one
must terminate it on `KeyboardInterrupt` itself (`transcode()` does; `subprocess.run` already
kills its child). `terminate_tree()` kills a detached child *and* its children (process group
on POSIX, `taskkill /T` on Windows).

## HandBrake (`_common/handbrake.py`)

`wait_stable`, `load_preset`, `read_preset_settings`, `list_presets`, `transcode`,
`available_encoders`, `presets_dir`/`set_presets_dir`, and the stderr-scraping progress parser.
`transcode()` takes `extra_args` (CLI flags overriding preset fields) and `low_priority`.
Preset stems resolve against compressvid's bundled `data/handbrake-presets/` (`hw-720`,
`hw-1080`).

### Preset audio

|Setting|Value|Why|
|---|---|---|
|`AudioTrackSelectionBehavior`|`all`|⚠️ `first` silently discards second-language and commentary tracks|
|`AudioEncoder`|`av_aac`|Passthrough measured ~28% larger on a PCM+DTS+AAC source (DTS copies through at 1411 kbps)|
|`AudioMixdown`|`stereo`|ffmpeg's `av_aac` is weak at multichannel: asked for 384 kbps on 5.1 it capped at ~250, and HandBrake's default gave 125|
|`AudioBitrate`|`160`|⚠️ `0` is not "auto" (gotchas §6)|
|`AudioCopyMask` / `AudioEncoderFallback`|`["copy:aac"]` / `av_aac`|Inert unless `AudioEncoder` is a `copy:*` passthrough; keep the mask minimal so it doesn't read as passthrough|

Track selection and encoding are two separate decisions; don't conflate them.

### Presets and 10-bit

The presets pin `VideoProfile: "main"` (8-bit only, not even valid for the 10-bit encoders), but
HandBrake resolves the mismatch: `-e x265_10bit` against a `main` preset still produces
`Main 10 / yuv420p10le`. So no `--encoder-profile` is emitted for 10-bit; an explicit override
would only be a second thing to keep in sync.

## Bit depth (`_common/ffprobe.py`)

Read from ffprobe's `pix_fmt` (`bits_per_raw_sample` is often `N/A` for HEVC). The parser requires
the `le`/`be` suffix that only appears above 8 bits; without it, 8-bit layouts whose *names*
contain digits (`yuv410p`, `yuv411p`) read as high bit depth. Semi-planar `p010`/`p012`/`p016`
don't fit the rule and are special-cased.

## ffmpeg encoder selection (`_common/encoders.py`)

Used by every script that re-encodes with ffmpeg (downscalevid, concatvid).

- Picks an encoder by **probing**: it encodes one throwaway lavfi frame with the exact encoder
  and rate-control args it would use. ⚠️ `ffmpeg -encoders` lists everything the build was
  compiled with, whether or not the hardware exists (gotchas §8).
- Backends `nvidia` (NVENC), `amd` (AMF), `apple` (VideoToolbox), no Intel QSV or VAAPI. Each
  carries its own quality args: there's no portable `-crf` for hardware encoders. Probe order:
  macOS `apple`; Windows and elsewhere `nvidia`, `amd`; then CPU (`libx264`/`libx265`).
- VideoToolbox's `-q:v` mode only works on Apple silicon; the probe rejects it on Intel Macs.
- Selection is flag → env var → default: `-g/--gpu` → `DOWNSCALEVID_GPU` / `CONCATVID_GPU`
  (each script owns its env var and passes it to `gpu_preference()`) → `auto`.
- An *auto*-selected GPU that fails mid-encode is retried once on the CPU; an explicitly
  requested one is not.
- ⚠️ Verify changes on real hardware: a wrong rate-control flag fails the probe and silently
  demotes the script to CPU encoding.
