# Big-picture plan: toolbox, vidlib and repo cleanup

Status: **planning, nothing decided or built yet** (started 2026-12-01).
This is a handoff from a planning session so the next session can pick up the discussion.
Nothing here is agreed until the open questions at the bottom are answered.

## What the owner wants

1. **A project-documentation skill**, like one used in another of their projects (a detailed
   write-up of the whole project). The next step is to read that skill and copy its shape.
2. **More work on vidlib, as a separate app.** It has outgrown the toolbox. The owner is
   considering a real web framework (React or similar).
3. **A web interface for the whole toolbox.** There are too many commands to remember how
   to use; a UI that runs them interactively would help.
4. **Network access, Jellyfin-style.** vidlib (and the toolbox UI) running on the owner's
   home server, reachable from other devices on the network.
5. **A wider GitHub cleanup** of the personal `shubhs-dev` repos: keep, merge, split, archive,
   delete.

## Where things stand (2026-12-01)

- About 14.8k lines of Python, 20 commands, 98 commits. Most recent work is in vidlib.
- `vidlib/cli.py` is 2,122 lines; the next biggest file is `vidlib/db.py` at 792. vidlib is
  about 6–7k lines in total, with its own database, server, web page and design history.
- `CLAUDE.md` is 710 lines and loads into every session, much of it vidlib design notes.
  `README.md` is 1,096 lines.

## Recommendations so far

### 1. Docs: a project skill in place of most of CLAUDE.md

- Cut CLAUDE.md to about 100 lines: commands, cross-cutting conventions, git workflow and a
  map of where things are.
- Add a project skill with one reference file per area (vidlib pipeline, vidlib db, naming
  parsers, encoders, …), loaded only when relevant.
- Keep the *why* (the hard-won decisions) and leave out restatements of the code, which go stale.
- **Next:** read the skill from the other project and copy its structure.

### 2. vidlib as its own app

- New repo. `shubhs-dev/cineshrink` is empty (README + licence only) and could take the name.
- Backend: FastAPI or Starlette instead of stdlib `http.server`, for auth middleware,
  SSE/websockets, and an OpenAPI schema that can generate a typed frontend client. The
  pipeline, db and naming code move over mostly unchanged.
- Frontend: React + Vite + TypeScript, built into static files that the Python app serves.
  One process and one container, no Node at runtime. Not Next.js, since server-side rendering
  isn't needed with a Python backend.
- vidlib depends on the toolbox package (it already runs `concatvid` as a module and uses
  `_common/handbrake.py`), so the dependency points from vidlib to toolbox.
- The "no dependencies, no build step" rule stays in toolbox and is lifted in the new app.

### 3. The toolbox web UI: a section of the same app

- One app with vidlib as its main section, and one login, one deployment and one dashboard.
- Media tools that work on the server's files suit the UI well: compress, downscale, concat,
  cut, flip, addsub/autosub, jellyname, kavitaname, mergemanga, sortmedia, finddupes, prunelib
  and so on.
- `cybermod` doesn't belong in a server UI: it modifies a game install on the Windows PC.
- Interactive prompts (prunelib's review, the y/n confirms) become "preview, then click
  confirm".
- A generic runner can read each script's argparse parser, build a form from it and stream
  the command's output live. That covers every tool cheaply; the most-used tools can get
  custom pages later.
- A cheap win either way: a `toolbox <name>` command that shows usage examples, not just
  `--help`.

### 4. Network access: the biggest change

- Today the design is "localhost only, no login", and the Host/Origin checks in
  `vidlib/server.py` are the whole security model. That has to be replaced.
- A real login is required: being on the home network isn't protection.
- The allowed hosts and bind address become configuration.
- Mac-specific behaviour needs re-thinking: `caffeinate`, VideoToolbox, the "disk can be
  unplugged" handling, and where the Trash goes on a headless Linux server.
- Deploy with Docker, with GPU passthrough if hardware encoding is wanted.
- SQLite is still fine if the database file lives on the server's own disk, not on a NAS share.

### Repo cleanup proposal (`shubhs-dev`; nothing done yet)

| Action | Repos |
|---|---|
| Keep | toolbox, firefox-extensions, party-planner, macos-ai-menu, json-merge |
| Merge in | `hide-shorts` → `firefox-extensions` (a browser extension; it becomes another folder there) |
| Repurpose | `cineshrink` → the vidlib app |
| Delete (empty) | `pdf-reader`, `udemy-terraform-associate-2024` |
| Archive (learning/course work) | `algorithms`, `learning-docker`, `my-journey-with-graphql`, `learning-notes`, `simple-todo-app` (a tech-test task) |
| Fix or delete | `atshubh`: a profile README, but GitHub only displays one from a repo named exactly after the username (`shubhs-dev`) |
| Delete unless patched | forks `vscode-peacock`, `angular-mydatepicker` |
| Move out of toolbox | `inventory.html` (an unrelated static page) |

Idea: `firefox-extensions/video-helper` copies a page's URL plus some text from it, which is
exactly what vidlib's paste box takes. With vidlib on the network, it could get a
"send to vidlib" button.

The Create-Digital-Solutions org (work repos) is out of scope unless the owner says otherwise.

## Proposed order

Change one thing at a time; the app keeps working after each step.

0. Docs restructure and repo cleanup. Cheap and independent.
1. Move vidlib into its own repo unchanged: same behaviour, tests green.
2. Make the backend server-ready (FastAPI, a login, Docker) and deploy it on the server with
   the *current* plain page.
3. React frontend, one tab at a time.
4. Tools section in the app, starting with the generic runner.
5. Toolbox cleanup once vidlib has moved out: a slimmer `_common`, and `toolbox <name>` with
   examples.

## Open questions (for the owner)

1. **The server:** what OS and hardware (GPU or not)? Is it on all the time? Does the video
   library live on its disks, or stay on the Mac's external drive?
2. **Encoding:** should it run on the server, or stay on the Mac with the server only serving
   the library?
3. **Access:** LAN only, or reachable from outside too (e.g. Tailscale)? This decides how
   serious the login has to be.
4. **Frontend:** React specifically (familiar from work), or open to alternatives? The
   recommendation is React + Vite either way.
5. **Repos:** is the cleanup table right? Does `cineshrink` become the app's name?
6. **Docs skill:** which project has the skill to copy?

When these are answered, turn this file into the agreed plan and start on step 0.
