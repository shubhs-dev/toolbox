# vidlib: web server, page and library lock

## `server.py`

Stdlib `ThreadingHTTPServer` on `127.0.0.1` only. The page is package data in `data/web/`
(`index.html`, `app.js`, `app.css`; no build step); live state goes over Server-Sent Events
(`/api/events`, throttled to `EVENT_INTERVAL`, 0.25 s).

### ⚠️ Request checks: localhost isn't protection

Any open web page can send requests to localhost, so:

|Check|Stops|
|---|---|
|Host header must be `127.0.0.1:<port>` or `localhost:<port>`|DNS rebinding|
|A request with an Origin must carry this server's own|Cross-site requests|
|Every write takes a JSON body (`application/json`)|Cross-site form posts: a cross-site JSON POST needs a CORS preflight nothing answers|

Don't loosen any of them.

### The page

- `app.js` holds no naming logic: it posts the title and roles (or hand-edited fields) to
  `/api/name` and renders the answer (`naming-and-parts.md`).
- ⚠️ Download rows are updated in place (`renderRow`, keyed by id; buttons rebuilt only on a
  status change), never rebuilt per event. State arrives every `EVENT_INTERVAL` while something
  downloads, and a button replaced between mousedown and mouseup gets no click.
- The page runs only in watch mode (`wants_web`): not with `-W`, `-n`, `-O`, `-s`, `-I`, reports
  or queries.

### Ports

A taken port isn't fatal: `bind_server` moves the page to the next free one (up to
`PORT_TRIES`, 20) with a warning, so vidlibs on different libraries run side by side.
`allow_reuse_address` is off on Windows, where `SO_REUSEADDR` would let a second server bind a
port that's already listening; a busy port is `EADDRINUSE`, or `WSAEADDRINUSE` on Windows.

### Tests

`tests/test_vidlib_web.py` drives the API with a fake `yt-dlp` (POSIX only).
`tests/test_vidlib_ui.py` is a Playwright smoke test that skips unless run with
`uv run --with playwright pytest tests/test_vidlib_ui.py` (CI doesn't install it);
`CHROMIUM_PATH` picks the browser binary.

## `instance.py`: `LibraryLock`

Keeps two vidlibs off one library: two pipelines would encode, move and trash the same files,
and two download queues would share one table. The port can't be the guard, since a busy port
just moves the page.

- An OS lock (`flock`; Windows `msvcrt.locking` on byte 0) on `.vidlib.lock` in the root, so a
  crash releases it and the leftover file never blocks.
- After byte 0 the file holds a note (pid, page URL) for the refusal message.
- Every run takes it, before the database is opened, except `read_only` runs: a dry run,
  reports and queries. `-A` takes it only to file what it adopted (`pipeline.md`).
