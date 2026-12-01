# vidlib: downloads (`fetcher.py`, `downloads.py`)

## `fetcher.py`: yt-dlp (+ aria2c) jobs

Runs jobs in worker threads and reports only through callbacks (`on_start`, `on_line` with a
parsed `Progress`, `on_done`), never printing.

- Every job writes into its own folder, so the finished file is whatever non-partial file is
  left there: no guessing yt-dlp's extension or the title an unnamed download gets.
- aria2c gets `--summary-interval=1 --show-console-readout=false`, after yt-dlp's own options so
  they win. Its live readout is buffered until exit when writing into a pipe (0% then 100%);
  the per-second summary line is flushed and parsed, its banner lines dropped (`_SUMMARY_NOISE`).
- yt-dlp starts with `detached_kwargs()` and is cancelled with `tooling.terminate_tree()`.
  ⚠️ aria2c is yt-dlp's child and inherits the pipe: terminating yt-dlp alone leaves aria2c
  downloading and the job "running" until it finishes.
- A job cancelled before it starts still calls `on_done`.
- Leaving the `Engine` context on an exception cancels everything, so no yt-dlp outlives a
  Ctrl+C. Quitting goes through `Engine.stop()`: terminate, `STOP_GRACE` (3 s), then SIGKILL.
  aria2c's "graceful" shutdown can take long, and Python waits for every non-daemon thread (the
  pool's) before exiting: an unbounded wait hangs vidlib after "Stopped.", and a second Ctrl+C
  prints a traceback from the interpreter's shutdown.
- Title fetches run on daemon threads for the same reason, and every manager callback checks
  `_closing` first: after shutdown the database is closed.

## `downloads.py`: the queue (`DownloadManager`)

Rows in the `downloads` table (schema 3). Statuses:

```
naming ──► queued ──► downloading ──► downloaded ──► imported
 (bulk paste: waiting for a name                     failed / cancelled
  while its title is fetched)
```

- Jobs run in `<target>/_incoming/<id>/`. In library mode a finished file moves straight into the
  root (`imported`); in download-only mode (`-X DIR`) into DIR (`downloaded`) until
  `import_waiting()` moves it.
- **`move_file` never overwrites:** a clash leaves the file where it is, `downloaded` with the
  reason in `error`. Across disks it copies to a hidden `.name.vidlib-partial`, checks the size,
  then renames and removes the source.
- It has its own `LibraryDB(shared=True)` connection, used only under its lock, alongside the
  pipeline's on the main thread (WAL).
- On shutdown the running rows keep `downloading` (`_closing` stops `_on_done` from marking them
  cancelled) and `start()` requeues them.
- `.video-download-queue.json` (an earlier tool's queue) in the target folder is imported once
  and renamed `.migrated`.
- **Clearing** or removing a download that got somewhere (`downloaded`/`imported`) only sets
  `cleared` (schema 5). It stays on record so `seen()` can say "already downloaded on …, now
  at …" when the same video's link is pasted again: a warning, never a block.
- **Links are compared by `url_key`:** YouTube by video id across hosts and parameters,
  anything else without its fragment and trailing slash. The in-queue duplicate check uses it
  too.
- An imported download follows its video: `video_settled` gets the final path from the
  pipeline (`pipeline.md`, `PipelineStatus`).
