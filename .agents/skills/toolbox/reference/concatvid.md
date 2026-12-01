# concatvid

Joins the parts of a video with ffmpeg's concat demuxer, normalizing parts first when they
can't be stream-copied together. vidlib's merges run this module too (`vidlib/naming-and-parts.md`).

## Two modes, one `concat_group()`

|Mode|Order|Output|
|---|---|---|
|File list (`concatvid a.mp4 b.mp4`)|As *given*, never re-sorted by sequence number: the user chose it|Optional `-o/--output`; a bare name lands next to the first part|
|`-a/--auto [DIR]`|Folder scan, grouped and sorted by sequence number|`-o` rejected: one name, possibly several outputs|

- The scan is opt-in: bare `concatvid`, or a lone directory argument, is an error pointing at
  `-a`, rather than silently scanning.
- `-o`'s extension check is against `VIDEO_EXTS`, not `Path.suffix`, so `-o "Trip v1.2"`
  becomes `Trip v1.2.mp4`.
- Fallback outputs are `<base>.concat<N>`, and `split_sequence` refuses those stems, so a later
  scan can't re-concatenate (and trash) concatvid's own output.

## Normalization plan (`core.py`)

When a group's parts can't be stream-copy concatenated:

- The target format is a per-property **majority vote** across the parts, except resolution,
  which is the group's **smallest** (parts are only ever downscaled), and codecs with no encoder
  in `_common/encoders.py`, which fall back to H.264/AAC.
- ⚠️ Video and audio are decided independently: a part that only disagrees on audio gets
  `-c:v copy`. Don't collapse them into one "re-encode the whole part" branch: it's the common
  case and the expensive one to get wrong.
- Normalized parts are mapped `-map 0:V:0 -map 0:a:0` (first video and audio only), so when any part carries extra streams
  *and* a re-encode is needed, every part is normalized to keep stream layouts identical.
- A group where some parts have audio and others don't is skipped: reconciling it would mean
  synthesizing silent tracks.

## The final concat

- Tracks are mapped explicitly (`-map 0:V -map 0:a? -map 0:s?`; capital `V` skips cover art):
  the concat demuxer otherwise keeps one track per type.
- The demuxer takes its stream list from the first part, so a difference in the count *or
  format* of any non-primary track (`StreamInfo.track_layout`) is a mismatch like any other and
  goes through the drop-extras normalization. Once every track is mapped, a second audio track
  that's AC3 in one part and AAC in the next would otherwise be copied into one corrupt track.
- Cover art (`attached_pic`) is filtered out in `parse_streams` and never counts.
- ⚠️ Parts are trashed only after the output's duration is checked against the sum of the
  parts' (gotchas §1). Don't replace that with the exit code.
