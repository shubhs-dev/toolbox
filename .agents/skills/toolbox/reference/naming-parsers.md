# Filename parsers: jellyname and kavitaname

Both are tokenize-then-classify parsers in `core.py`, pinned by real-world fixtures
(`tests/fixtures/jellyname.json`, `kavitaname.json`). Both are tested to be no-ops on their own
output. ⚠️ This is the most fragile logic in the repo: change a rule by adding fixture rows
first, never by reasoning about a regex in isolation. Both strip Windows-illegal characters
with `_common/pathsafe.py`: the libraries live on SMB/NTFS shares whatever the client OS.

## jellyname (Jellyfin movie/TV names)

- The stem is split into whitespace/bracket-delimited tokens. A season/episode marker
  (`SxxExx`, optionally `SxxExx-Eyy`/`SxxExxEyy`) or a release year, matched as a **whole
  token** (never a substring `.search`), anchors the title/show-name split.
- Every other token is classified against ordered dictionaries, first match wins:
  `RESOLUTION_TAGS`, `HDR_TAGS`, `AUDIO_TAGS`, `VIDEO_CODEC_TAGS`, `BIT_DEPTH_TAGS`,
  `SOURCE_TAGS`, `EDITION_TAGS` → `MediaTags`. Recognised tags are kept in a bracketed suffix;
  only unrecognised tokens (release groups, hashes, fansub tags) are dropped.
- `MediaTags.hdr` is a list, like `audio`: `DV.HDR10` is both, and keeping one lost Dolby Vision.
- Two qualifiers stay in the title (`_title_qualifier`):
  - a country code from `REGION_CODES`: `(US)` anywhere, or bare and upper-case just before
    the anchor as scene names write it (`The.Office.US.S02E05`);
  - for a TV show only, its year, rendered `Fargo (2014)` as Jellyfin names shows.
  Neither applies to the first token, so a show *called* `Us` or `1923` keeps its name.
- `apply_probed_tags` fills only fields the filename left blank. The ffprobe call lives in
  `cli.py` and is injected, keeping `core.py` I/O-free.

## kavitaname (Kavita manga/comic names)

The vocabulary is ported from Kavita's own scanner (`Kavita.Services/Scanner/Parser.cs`), not
from release-group conventions. The invariant is a **round trip**: the filename it *emits* must
be what Kavita reads back. `tests/test_kavitaname.py` re-parses output through kavitaname's
*own* parser only; ⚠️ a change to the output vocabulary still needs checking against Kavita's
`MangaVolumeRegex`/`MangaChapterRegex`.

- **Output vocabulary is narrow on purpose:** only `c{ch:03d}`, `(v{vol:02d})`, `v{vol:02d}`
  and `SP{NN}`, the forms verified to survive Kavita's re-parse. Don't widen it to "preserve" an
  input spelling.
- **Specials:** `SP\d+` in the filename is Kavita's only real trigger (`Parser.IsSpecial` →
  `HasSpecialMarker`), so emitting it is the point of the specials path. A keyword like "Omake"
  promotes a file to special only when *neither* a volume nor a chapter was parsed
  (`BasicParser.cs`: `IsDefaultChapter && IsLooseLeafVolume && isSpecial`), so
  `v20 c171-180 Omake` is a chapter. A trailing keyword on a numbered file becomes
  `ChapterInfo.descriptor` and is kept: dropping it would rename `One Piece v01 Omake` onto
  `One Piece v01` and collide with the real volume.
- **Duplicate markers** (`drop_duplicate_markers`, from Kavita's
  `RemoveDuplicateVolumeIfExists`/`RemoveDuplicateChapterIfExists`): a *second* volume/chapter
  marker describes the contents, not the file, so everything from it onward is truncated.
  Ranges `v1-v2`/`c1-c4` are one value and exempt.
- **Dashes:** standalone `-` tokens are kept (jellyname drops them): a dash is part of the
  series name often enough (`86 - Eighty Six`, `Goblin Slayer Side Story - Year One`), and no
  anchor pattern matches a bare dash.
- **Bare trailing number** (`Hinowa ga CRUSH! 018`) never fires on the first token, so a series
  that *starts* with a number isn't eaten. Consumed token indices are tracked so a `Vol. 10`
  pair can't have its `10` re-read as a chapter.
- **`ComicInfo.xml`** is read with stdlib `zipfile` from zip-based archives (`cbz`, `zip`, `cbt`,
  `epub`); `.cbr`/`.cb7` would need a new dependency, so only their filenames parse. Like
  jellyname's probe, it fills only blank fields and is injected from `cli.py`.
- **Volume map** (`-m/--volume-map`, a user-supplied path, not package data) accepts both
  mergemanga's JSON schema and the pipe-delimited form (`vol|first|last|Title`, `#` comments),
  detected from content, not extension. Keep both: mergemanga's bundled map is JSON, and
  existing pipe-format maps must keep working.
