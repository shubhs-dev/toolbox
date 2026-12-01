# vidlib: Library and Review tabs, thumbnails, fingerprints

## Library tab (`library.py`)

- **⚠️ Path safety:** every action takes a root-relative path and first checks the *database*
  knows it (`_known`), so a crafted path (`../x`) can never reach a file outside the library.
- **Filters:** person and collection match *exactly* (`db.search(exact=True)`): the page only
  sends values picked from its lists, and picking "Ali" mustn't show Alice. The search box (`q`)
  and the CLI's `-a`/`-c` stay partial.
- **Sorting** (`SORTS`, `sort_videos`) is server-side, after filtering, before paging. Each order
  has its own starting direction (size, length, resolution, date added: largest/newest first;
  name, people, collection: A–Z), reported back so the page's direction button shows the truth.
  "Recently added" is the file's mtime: vidlib doesn't track watching. Videos with nothing to
  sort by go last either way; the Duplicates view keeps its grouping and ignores the sort.
- **Rename** builds the name with `naming.from_fields` (the library's spellings, the same checks
  as a download), keeps the `[tags]`, moves the file into its collection's folder as the pipeline
  would find it (`cli.find_folder`, imported lazily because cli imports the server) and moves its
  row with `db.move`. It refuses to overwrite, except a case-only rename of the same file.
- **Trash** goes through `move_to_trash`. Rename and trash both refuse the root file the pipeline
  is working on.
- It shares the download manager's connection and lock.

## Review tab (`Library.decide`)

Settles a file parked in `_review/` against the library copy it was compared with:

|Choice|Effect|
|---|---|
|*new*|Trash the library copy|
|*old*|Trash the parked file|
|*both*|Rename the parked file; its match key must differ from the copy's|

A kept file goes back to the **root** for the pipeline to file. Its row becomes `compressed`
(sort only), except a `downgrade` parked before any encode (`backend` empty), whose row is
dropped so the pipeline encodes it as new input. ⚠️ `review` is in `DONE_STATUSES`, so keeping
that row would file a raw source unencoded.

## Thumbnails and filmstrips (`index.py`)

- **One ffmpeg run** (`render`) makes a video's thumbnail, filmstrip and content fingerprint:
  12 input seeks at `core.fp_positions` (`STRIP_FRAMES = core.FP_FRAMES`) plus one at 10%. Each
  seeked frame is `split` into the filmstrip (`hstack`) and a 9×8 greyscale `vstack` piped out
  raw for `core.dhash`.
- ⚠️ A seek past a file's real end stops the whole graph, so a failed run falls back to a frame
  at a time (`_render_slowly`).
- The filmstrip is one JPEG stepped through by `background-position` on hover: no video is
  streamed, so any container or codec works and nothing autoplays.
- **Cache** in `.vidlib-cache/thumbs/` is keyed by size + mtime, **not path**, so a rename or the
  pipeline filing a video keeps its images. `prune_cache` deletes what no row has.
- `Library.prepare` runs renders with at most two ffmpeg runs at once across page requests and
  the background indexer. A page request for a missing thumbnail makes only that one frame
  (`make_thumbnail`), so a first browse isn't held up by whole renders.
- **`Indexer`** is the page's background worker: a daemon thread with a killable `Runner`, low
  priority via `nice` (`preexec_fn` isn't thread-safe). It skips a pass while the disk is
  unplugged and doesn't retry an unreadable file in the same run. `vidlib -I` is the same pass in
  the terminal. Not in download-only mode, and not for files in the root: those are pipeline
  input, fingerprinted when processed, and on Windows a file held open can't be renamed to
  `.processing`.

## Content fingerprints (`core.same_content`, `videos.fingerprint`)

A *second* identity beside the match key, deliberately weaker.

- Frames are taken at fractions of the length, so only videos within `lengths_close` (2 s or 2%)
  are compared. The answer is True / False / **None** ("can't tell"): an extra intro or a cut
  ending is None, not False.
- **They act in exactly one place:** `resolve_duplicate` returns `core.DIFFERENT` when a name
  match's picture is clearly different, which parks the file instead of letting an "upgrade"
  trash an unrelated video.
- A picture match under another name (`lookalikes`) is only reported, never parked: "keep both"
  from Review would send it straight back to be parked again. `db.duplicate_sets` lists them
  (Duplicates view, `-D`) with the reason; "Not the same video" stores the set in
  `duplicate_dismissals`, hidden until a new video joins it, like `part_dismissals`.
- The pipeline fingerprints each arrival before the encode and records it on the result (the
  picture doesn't change).
- `db.set_fingerprint` writes only if the row's size + mtime still match the file that was read.
  `sync_library` clears a fingerprint when a known file's size changes (`db.md`).
