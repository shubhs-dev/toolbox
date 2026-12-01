# vidlib: the library database (`db.py`)

`.vidlib.db` in the library root: stdlib `sqlite3`, WAL. The library is always on a local
disk, never a network share, where SQLite's locking is unreliable.

## Identity: the match key

A video is identified by `core.parse_name(...).key`: the *set* of people (split on commas, `&`
and the whole word `and`, any case), the title and the collection, all case- and
spacing-insensitive, tags ignored. Reordered people or a different tag group don't make a known
video look new.

- Only a *complete* name (all three fields, none empty) is split into fields. Anything else gets
  no people, no collection, its whole base name as the title and `key is None`, so it never
  creates a person, matches a duplicate or shows up in a person/collection search (`-l -U` lists
  them).
- Name-derived columns are recomputed from the path on every write; never set them directly.
- `prune_people` drops people no video mentions; it runs at the end of each sync.
- A second, weaker identity, the content fingerprint, is in `library-review.md`.

## Schema and migrations

`PRAGMA user_version`, `SCHEMA_VERSION = 7`. ⚠️ A schema change is a new step in
`_migrate_schema`, never an edit to `_SCHEMA` (existing libraries only run the steps).

|Version|Adds|
|---|---|
|2|Name-derived columns under the complete-name rule: the step re-derives every row and prunes people|
|3|`downloads` table (`downloads.md`)|
|4|`part_dismissals`|
|5|`downloads.cleared`|
|6|`skipped_segments` (`naming-and-parts.md`)|
|7|`videos.fingerprint`, `duplicate_dismissals`|

The v2 step rewrites rows through today's columns, so it adds the fingerprint column first
(`_add_fingerprint_column`, idempotent).

One-off imports from earlier tools:

- `import_json_log` migrates a `.optimiselib.json` log once, renaming it `.migrated`.
- `LibraryDB.open` renames a library's `.optimiselib.db` (+ `-wal`/`-shm`) to `.vidlib.db` when
  there's no `.vidlib.db`; with both present the `.optimiselib.db` is left alone and warned about.

## Walking the library

`library_files`, `all_videos` and `find_folder` prune:

- **`_incoming/`** (`INCOMING_DIR`), where downloads and merges are written. ⚠️ `sync_library`
  records any unknown file in a subfolder as already sorted, so a half-downloaded file there
  would never be encoded.
- **Any folder holding `.vidlib-ignore`** (`IGNORE_FILE`): the user's way to keep files out of
  the library. `sync_library` drops rows inside such a folder, and rows whose file turns up in
  one (by size + mtime), instead of marking them missing. `_finish` won't file into a marked
  collection folder (the file waits in the root, `skipped` with reason `IGNORED_DESTINATION`,
  not retried), and neither will a rename.

## `sync_library()` (before each poll)

|On disk|Database|Result|
|---|---|---|
|File at a new path, exact size + mtime of a vanished row|Row gone from its path|Renamed or moved by hand: the row follows it|
|Unknown file in a folder or `_review/`|—|Recorded as already compressed: the pipeline never touches subfolders|
|Unknown file in the root|—|Left alone: pipeline input|
|—|Row whose file is gone|Marked `missing`|
|Known file, size or mtime differ|Row|Refreshed: copying the library to another filesystem rounds mtimes (HFS+ whole seconds, exFAT 10 ms), and stale ones break every later rename match|
|Known file, *size* changed|Row with a fingerprint|Fingerprint cleared (a disk copy only moves the mtime)|

Duplicate lookup (`resolve_duplicate`) is library-wide by match key, ignoring `_review/` copies
(a decision still waiting on the user).

## Connections

The pipeline's connection lives on the main thread. The download manager opens its own
`LibraryDB(shared=True)` connection, used only under its lock, and the Library tab shares it.
