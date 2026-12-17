# Big-picture plan: toolbox, vidlib and repo cleanup

Status: **steps 0–3 built, reviewed and cut over; the follow-up cleanup is done (2026-12-02).**
clipvault v0.1.2 (pinned to toolbox v0.2.0) runs on the M4 at `localhost`. **Step 4 (the tools
section in the web app) is dropped** for now: not worth the effort; revisit one piece at a time if a
need comes up. "Send to clipvault" in `video-helper` is built (clipvault v0.1.3, video-helper
1.2.0). Deferred: Tailscale (cutover step 8) and the GitHub username.
Sections marked *decided* or *agreed* are agreed with the owner; anything else is a proposal.

## Cleanup after the cutover *(done 2026-12-02)*

- toolbox v0.2.0 (toolbox#79): ships `py.typed`; every command's `--help` ends with `Examples:`
  and `toolbox NAME` prints them. Every `_common` module is still used, so none were removed.
- clipvault#14: removed the vidlib transition code (dual lock, old-name renames, `VIDLIB_*`
  variables, `.vidlib-partial` sweep) and the Windows-only code; `.vidlib-ignore` stays honoured.
  Out-of-range ids answer 404.
- clipvault#15 → v0.1.2: pinned to toolbox `v0.2.0`; no pyright opt-out left.
- On the M4: `clipvault -u`, restart it, then (with clipvault stopped) delete the library's
  leftover `.vidlib.lock`.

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

Model: the `collect-purchase-platform` skill in
`~/Developer/avios/collect-purchase/agent-skills/` (read 2026-12-01). What we copy from it:

- **A short `SKILL.md` entry point**: frontmatter `name` and a `description` that says *when to
  load it*, a one-paragraph purpose, a "read on demand" table (file → read it when…), a
  30-second mental model, and a short **non-negotiables** list.
- **`reference/` files loaded on demand**, each with its own trigger in that table. Tables
  over prose for structured facts; ⚠️ marks traps.
- **A gotchas file** of known landmines, ordered by blast radius, with numbered sections that
  never get renumbered so other docs can cite `§3`.
- **Writing rules**: current facts only (no "now", "no longer", "used to"); code wins, so
  verify claims and recount numbers; keep the *why* and drop restatements of the code.
- **Root agent doc stays small and points to the skill in one line.**
  `.github/copilot-instructions.md` stays a one-line pointer to it.

What we don't copy: the shared repo, `install.sh` and the launchd auto-update. Those exist to
share skills across a team and many repos. Ours is one repo, so the skill lives in the repo
itself.

Proposed shape for toolbox:

|File|Holds|From today's CLAUDE.md|
|---|---|---|
|`CLAUDE.md` (~100 lines)|Commands, CI, types/tests rules, package layout, `_common` map, git workflow, "when modifying scripts", pointer to the skill|Overview, Commands, Types, Tests, Package layout, Git Workflow, When Modifying|
|`SKILL.md`|Mental model of the package, the reference table, non-negotiables (trash never delete, `_common` reuse, docstring is `--help`, no new deps, flag → env → default)|Shared modules, Dependencies|
|`reference/media-encoding.md`|HandBrake presets and audio decisions, encoder probing, bit depth|Encoder/HandBrake/audio notes|
|`reference/concatvid.md`|Normalization plan, explicit maps, length check|concatvid notes|
|`reference/naming-parsers.md`|jellyname and kavitaname: tokenize-then-classify, Kavita round trip, fixtures|jellyname/kavitaname notes|
|`reference/small-scripts.md`|prunelib, wallready, cybermod, mergemanga, autosub, downscalevid|Their notes|
|`reference/vidlib/*.md`|Pipeline, db, naming, downloads, web/server, review/duplicates, parts/merge|The vidlib notes (~60% of CLAUDE.md)|
|`reference/gotchas.md`|Landmines across the repo, numbered (`AudioBitrate: 0`, concat demuxer exits 0, unplugged disk, `ffmpeg -encoders` lies…)|Pulled out of the sections above|

vidlib's references are kept in their own folder so they can move to the vidlib repo whole when
it splits out (step 1), and become that repo's skill.

**Location (decided):** `.agents/skills/toolbox/`, with a tracked symlink
`.claude/skills/toolbox → ../../.agents/skills/toolbox`, the same way the repo's other skills
(`tdd`, `pr`, `grilling`, …) are set up. Codex and Copilot read `.agents/skills/`; Claude reads
it through the link.

**Timing (decided):** docs first, before the vidlib split. Every later session, including
the ones that move vidlib, then loads the slim `CLAUDE.md`, and `reference/vidlib/` moves to
the new repo whole as the start of its own skill.

### 2. vidlib as its own app

- New repo **`shubhs-dev/clipvault`** (decided). `cineshrink` isn't reused; its fate is in the
  cleanup table.
- **Everything is renamed to `clipvault`** (decided): the repo, the command, the Python package
  and the page title. Files in the library follow: `.vidlib.db` (+ `-wal`/`-shm`) →
  `.clipvault.db`, `.vidlib.lock`, `.vidlib-cache/`, `.vidlib-ignore`. The rename uses the
  same one-off rename-on-open path that `.optimiselib.db` → `.vidlib.db` used: rename only
  when the new name doesn't exist yet, and warn if both do. `.vidlib-ignore` files are read
  under either name, since they're spread through the library by hand. The rename is part of
  step 1 (the move), so the moved app ships under its own name from the start.
- Backend: FastAPI or Starlette instead of stdlib `http.server`, for auth middleware,
  SSE/websockets, and an OpenAPI schema that can generate a typed frontend client. The
  pipeline, db and naming code move over mostly unchanged.
- Frontend (decided): **React + Vite + TypeScript + shadcn/ui** (Base UI primitives, the CLI's
  `base-nova` style, chosen 2026-12-01 over Radix; + Tailwind,
  components copied into the repo and owned, not a dependency to upgrade). Alternatives weighed:
  Svelte 5 (leaner, but new to the owner, with a smaller ecosystem), Vue (no clear win),
  htmx (too thin for vidlib's naming/review/filmstrip screens) and today's plain JS (only as
  the step-2 stopgap). Building blocks that fit: shadcn's data table (TanStack Table) for
  the Library and Downloads lists, its Form (react-hook-form + zod) for the generic tool
  runner's argparse-generated forms, dialogs for "preview, then confirm", and its dark mode.
  TanStack Query for API and SSE state, and a typed client generated from FastAPI's OpenAPI
  schema. Built into static files that the Python app serves.
  One process, no Node at runtime. Not Next.js, since server-side rendering
  isn't needed with a Python backend.
- vidlib depends on the toolbox package (it already runs `concatvid` as a module and uses
  `_common/handbrake.py`), so the dependency points from vidlib to toolbox.

#### Sharing code between toolbox and clipvault *(decided: option A)*

What vidlib uses from toolbox today: `_common` (`console`, `trash`, `tooling`, `handbrake`,
`ffprobe`, `progress`, `humanize`, `pathsafe`, `confirm`) and `concatvid` (run as a module,
plus `concatvid.core`'s checks for the merge screen). The toolbox section of the app will also
need every command's argparse parser, to build its forms.

|Option|How|Verdict|
|---|---|---|
|**A. clipvault depends on the toolbox package from git**|`shubhs-toolbox` in clipvault's `pyproject.toml`, from a git URL pinned by uv's lock to a commit. Locally, a `[tool.uv.sources]` path entry makes it editable, so a change in `~/Developer/personal/toolbox` is picked up at once.|**Recommended.** One direction, no new repo, no publishing. It also puts every toolbox command in clipvault's environment, which the tools section needs anyway.|
|B. A third repo, `toolbox-common`, that both depend on|Extract `_common` into its own package.|Not now. A third repo to keep in step, for code only two repos use. Revisit if a third consumer appears.|
|C. One repo, two packages (uv workspace)|Put clipvault back next to toolbox.|Undoes the "own repo" decision.|
|D. Copy the files|Vendor `_common` into clipvault.|No: the two copies drift (the HandBrake progress parser, trash fallbacks).|

What option A needs:

- **Toolbox's public surface:** `_common`, each command's `build_parser()` and
  `concatvid.core` become an API that clipvault relies on. Every command needs a
  `build_parser()` function, separate from `main()` (part of step 4). A breaking change there
  means bumping clipvault's pin in the same sitting.
- **Bumping the pin:** `uv lock --upgrade-package shubhs-toolbox` in clipvault, done on
  purpose and through a PR, with clipvault's tests run locally against the new toolbox. No
  Dependabot (decided: lean workflows).
- **Stays in toolbox:** HandBrake presets and `_common/encoders.py`. Toolbox's
  "no dependencies, no build step" rule is untouched; clipvault's FastAPI/React stack doesn't
  leak back.
- **Nothing in `_common` moves.** Checked 2026-12-01: every module vidlib uses has at least one
  other user (`pathsafe` → jellyname, kavitaname; `handbrake` → compressvid; `encoders` →
  concatvid, downscalevid; …).
- The "no dependencies, no build step" rule stays in toolbox and is lifted in the new app.

### 3. The toolbox web UI: a section of the same app

- One app with vidlib as its main section, and one login, one deployment and one dashboard.
- Media tools that work on the server's files suit the UI well: compress, downscale, concat,
  cut, flip, addsub/autosub, jellyname, kavitaname, mergemanga, sortmedia, finddupes, prunelib
  and so on.
- `cybermod` doesn't belong in a server UI: it modifies a game install on the Windows PC.
- **Scope (decided):** every command gets a generic page except `cybermod`. Which ones earn a
  custom page is decided later, from using the generic pages, not guessed upfront.
- **Picking files (decided):** the page has its own file browser (the browser's file picker
  sees the viewer's device, not the Mac). It shows only configured roots: the 3 external disks
  and `~/Downloads`. Roots are configuration (flag → env var → default). The server resolves
  every path the page sends (following symlinks) and refuses anything outside a root, so a
  stolen login can't reach `~/.ssh`. A root whose disk is unplugged shows as unavailable;
  nothing ever creates a missing root's folders (the same rule as the library disk).
- **Prompts (decided): preview, then Confirm.** The runner gives a command no stdin. The page
  runs it with `-n/--dry-run` and shows the output; **Confirm** reruns the same arguments with
  `-y/--yes`. Every command that changes files gets both flags where it lacks them
  (`autosub`, `sortmedia`, `cutvid`, `flipvid`, `downscalevid`, `compressvid`, `addsub`, …;
  checked per command in step 4), which also helps in the terminal. A dry run must print the
  same plan the real run carries out. ⚠️ Files can change between preview and Confirm; that's
  accepted, since each command already re-checks what it touches (`-f` overwrite refusals,
  `atomic_output`).
- **`prunelib` gets a custom page:** a keep/delete checklist sent as one decision, in place of
  its typed `1 3 5-7` review.
- **Deferred to when step 4 is planned:** how jobs run (proposal: heavy tools join clipvault's
  one-heavy-job queue, light ones run at once, a Jobs list with live output and Cancel) and
  how `rich` output is shown in the page (proposal: fixed width, ANSI colours rendered).
- A generic runner can read each script's argparse parser, build a form from it and stream
  the command's output live. That covers every tool cheaply; the most-used tools can get
  custom pages later.
- A cheap win either way: a `toolbox <name>` command that shows usage examples, not just
  `--help`.

### 4. Network access: the biggest change

**The server (decided 2026-12-01):** the owner's M4 MacBook *is* the home server. Jellyfin and
the other apps already run there, and it has 3 external HDDs, each holding different libraries.
vidlib already runs on this same machine, so:

- **Encoding stays where it is**, on the Mac with VideoToolbox. There's no second machine.
- **The Mac-specific behaviour stays valid:** `caffeinate`, VideoToolbox, the "disk can be
  unplugged" handling and the macOS Trash. Nothing needs porting to Linux.
- **No Docker.** Docker on macOS runs a Linux VM with no access to the Apple GPU, so
  VideoToolbox would be lost. The app runs natively, started in a terminal as vidlib is today
  (no launchd service; decided in step 2).
- **SQLite stays.** The library's `.vidlib.db` lives on its external disk, which is local
  (USB), not a network share.
- **One library.** vidlib manages a single library on one of the disks; the other disks hold
  other apps' libraries (Jellyfin etc.). The app is built around one library root, with no
  library picker. Toolbox tools in the UI may still work on files on any disk.

**Access (decided):** through Tailscale only (refined in step 2: no plain-HTTP LAN access). Never exposed to the public internet.

What still changes:

- Today the design is "localhost only, no login", and the Host/Origin checks in
  `vidlib/server.py` are the whole security model. That has to be replaced.
- **A login is still required**, because being on the home network or the tailnet isn't
  protection. It's single-user: a password, stored hashed in the app's config, giving a
  session cookie (`HttpOnly`, `SameSite=Strict`). No user accounts or roles.
- **Keep the Origin and JSON-body checks** on top of the login. They still stop other websites
  from sending requests in the logged-in browser.
- **Allowed hosts become configuration:** `localhost`, `127.0.0.1` and the Mac's Tailscale name
  (`<mac>.<tailnet>.ts.net`). clipvault binds to `127.0.0.1`; `tailscale serve` forwards to it.
- **HTTPS through Tailscale:** `tailscale serve` gives the `ts.net` name a real certificate
  with nothing to manage. Every device uses the Tailscale name, at home too, so
  there's no plain HTTP anywhere *(decided in step 2)*.

### Repo cleanup (`shubhs-dev`; done 2026-12-02)

| Action | Repos |
|---|---|
| Keep | toolbox, firefox-extensions |
| Delete (owner's call, 2026-12-02) | `party-planner`, `macos-ai-menu`, `json-merge` |
| Rename | `firefox-extensions` → `browser-extensions` (see below) |
| Merge in | `hide-shorts` → `browser-extensions` (a browser extension; it becomes another folder there) |
| New | `clipvault`: the vidlib app |
| New | `agent-skills`: the owner's cross-repo skills (see 0c) |
| Delete (empty) | `pdf-reader`, `udemy-terraform-associate-2024`, `cineshrink` |
| Archive (learning/course work) | `algorithms`, `learning-docker`, `my-journey-with-graphql`, `learning-notes`, `simple-todo-app` (a tech-test task) |
| Fix or delete | `atshubh`: a profile README, but GitHub only displays one from a repo named exactly after the username (`shubhs-dev`) |
| Delete | fork `vscode-peacock` (no own commits) |
| Archive | fork `angular-mydatepicker` (has the owner's own commits) |
| Delete from toolbox | `inventory.html` (an unrelated static page; git history keeps it) |

#### `browser-extensions` *(decided)*

`firefox-extensions` is already a multi-extension repo: `epoch-converter/` and
`video-helper/`, each MV3, released by tag (`<name>-v<version>`) through `release.yml` as a
signed `.xpi`, with one shared self-hosted `updates.json`. "Monorepo" mostly means renaming it
and adding shared tooling:

- **Rename it on GitHub to `browser-extensions`.** ⚠️ Every installed extension checks
  `update_url: https://raw.githubusercontent.com/shubhs-dev/firefox-extensions/main/updates.json`,
  and `updates.json` links to `…/firefox-extensions/releases/download/…`. GitHub redirects a
  renamed repo's URLs, but only for as long as no new repo takes the old name. So: rename,
  release a new version of each extension with the new URLs, and never create a repo called
  `firefox-extensions` again. Installed copies follow the redirect to that release and then
  use the new URL. (Only the owner's own browsers have them, so reinstalling is the fallback.)
- **Shared tooling at the root:** one `package.json` with npm workspaces, one Prettier/ESLint
  config, `web-ext lint` in CI for every extension. Each extension stays a folder with its own
  manifest, version and release tag; `hide-shorts` moves in as a third folder with its git
  history (`git subtree add`).
- **Firefox first.** The name allows Chrome later: MV3 code mostly runs on both, but Chrome has
  no self-hosted updates outside enterprise policy, so it would mean the Chrome Web Store or
  "load unpacked". That's a per-extension decision when one is wanted.

#### Send to clipvault *(decided and built 2026-12-02: clipvault#16 → v0.1.3, browser-extensions#4 → video-helper 1.2.0)*

`video-helper` copies a page's URL plus a selector's text, which is what clipvault's paste box
takes. It gets a "Send to clipvault" action:

- **Opens clipvault prefilled; it doesn't queue.** The extension opens clipvault with the URL and
  page title, the paste box arrives filled, the name suggestion runs, and the owner checks the
  name and presses Add. No API change: same login cookie, same Origin check, no token. Queuing
  straight from the extension (a POST with an allow-listed `moz-extension://` origin or an API
  token) is the later option if the extra click annoys.
- **Used on the M4 only** for now, so the default address is `http://localhost:8642`; it's a
  setting in the extension's options, so the Tailscale address later needs no code change.
- **A setting picks what a toolbar click does**, "send" (default) or "copy"; the other action goes
  in the icon's right-click menu next to "Set CSS selector for this site…".
- **Reuses an open clipvault tab:** focus it and load the new URL there, else open a new tab.
  Needs the `tabs` permission (a one-time prompt on update). If the paste box holds text not yet
  added, clipvault asks before replacing it.
- How: the values go in the URL **fragment**
  (`#send?url=…&title=…`), so a reused tab changes only its hash: no reload, nothing lost, and the
  values never reach the server's logs. clipvault takes the fragment off the address before the
  router reads it and on `hashchange` (`frontend/src/lib/sent.ts`, read with
  `useSyncExternalStore`), and holds it through a login. Without a selector, the extension sends
  the tab's title.

The Create-Digital-Solutions org (work repos) is out of scope unless the owner says otherwise.

## Workflows and process *(decided 2026-12-01)*

Lean, since these are personal repos:

- **Process:** still a branch and a PR for every change (history, and a diff to review), but it
  merges as soon as the review is clean and the checks pass **locally**. Nobody waits for CI;
  CI on `main` is the safety net, and a red `main` is fixed forward straight away.
- **toolbox CI:** a PR runs ruff + pyright and pytest on Windows × 3.14; `main` runs pytest on
  Ubuntu (HandBrake) and Windows × 3.11 and 3.14. No macOS runner: development happens on a Mac,
  so the local checks cover it. Dependabot monthly, CI merging its minor and patch PRs
  *(decided 2026-12-17)*.
- **clipvault CI:** one macOS job; the release workflow (step 3); Playwright and the
  stale-schema check run locally.
- `firefox-extensions/release.yml` stays: it's how the extensions are signed and updated.

## Proposed order

Change one thing at a time; the app keeps working after each step.

0. Docs restructure and repo cleanup. Cheap and independent.
1. Move vidlib into its own repo unchanged: same behaviour, tests green.
2. Make the backend server-ready (FastAPI, a login, Tailscale) and run it on the Mac with
   the *current* plain page.
3. React frontend, one tab at a time.
4. Tools section in the app, starting with the generic runner.
5. Toolbox cleanup once vidlib has moved out: a slimmer `_common`, and `toolbox <name>` with
   examples.

## Step 0 in detail *(agreed 2026-12-01; username still open)*

Two independent parts, each its own PR or set of actions. Neither changes any code.

### 0a. Docs restructure (one PR in toolbox)

**Files:**

|Path|Content|
|---|---|
|`AGENTS.md`|The slim root doc, ~100 lines (see below). The real file *(decided)*|
|`CLAUDE.md`|`@AGENTS.md` only|
|`.github/copilot-instructions.md`|One-line pointer, retargeted to the root doc|
|`.agents/skills/toolbox/SKILL.md`|Entry point (see below)|
|`.agents/skills/toolbox/reference/*.md`|Loaded on demand|
|`.claude/skills/toolbox`|Tracked symlink → `../../.agents/skills/toolbox`|

**Root doc keeps:** overview (one paragraph), Commands (install, run, lint/type/test, smoke
test), CI, Types, Tests, Package layout, the `_common` module map (one line each), Git
Workflow, When Modifying Scripts, the writing rules for the docs themselves, and one line
pointing at the skill.

**`SKILL.md`:** a `description` that triggers on "changing a toolbox command's behaviour, its
encoding, naming or file-handling logic"; a 30-second model (one package, `cli.py`/`core.py`
split, `_common`, external binaries via subprocess); the read-on-demand table; and the
non-negotiables:

- Trash, never delete (`move_to_trash`); one-input-one-output scripts write through
  `_common/output.py`.
- The module docstring *is* `--help`; every flag has a short and long form.
- No new third-party dependencies; external tools are checked with `require_tool()`.
- Configurable paths follow flag → env var → default.
- Package data through `importlib.resources`, never `__file__`.
- Reuse `_common`; extract into it rather than duplicating across two scripts.

**Reference files, mapped from today's `CLAUDE.md` (line numbers at commit `b5b784e`):**

|File|Today's lines|Content|
|---|---|---|
|`reference/media-encoding.md`|154–202 (handbrake, encoders, tooling parts), 224–233, 373–389|Encoder probing, HandBrake presets and their audio decisions, detached children|
|`reference/concatvid.md`|234–262|Normalization plan, explicit maps, length check, the two modes|
|`reference/naming-parsers.md`|393–453|kavitaname and jellyname: tokenize-then-classify, the Kavita round trip, fixtures|
|`reference/small-scripts.md`|213–223, 263–265, 390–392, 639–672|mergemanga, cybermod, downscalevid, autosub, prunelib, wallready|
|`reference/vidlib/` (several files)|88–108, 266–372, 454–638|Pipeline and encoding choices, db, naming and parts, downloads, web/server/lock, review/library/fingerprints. Split along the module seams; moves to clipvault in step 1|
|`reference/gotchas.md`|pulled from all of the above|Numbered landmines, ordered by blast radius (`AudioBitrate: 0`; the concat demuxer exits 0 on a bad part; `ffmpeg -encoders` lists encoders that don't work; nothing creates a missing disk's folders; …). Sections are never renumbered|

**Rules while moving text:** current facts only (drop "previously", "the old version",
"no longer"); verify each claim against the code and recount numbers; keep the *why*, drop
sentences that only restate code; tables for structured facts; ⚠️ marks traps.

**Out of scope:** `README.md` (user-facing; vidlib's 285-line section leaves with step 1),
and the other skills in `.agents/skills/`.

**Done when:** the root doc is ≤ ~120 lines; every fact in today's `CLAUDE.md` is either in
the root doc, in a reference file or deliberately dropped (listed in the PR description);
`tests/test_project.py` and CI are green; and a fresh session asked about, say, concatvid's
length check finds it through the skill.

### 0c. Where skills live *(decided 2026-12-01)*

Split by what the knowledge is about, the way the purchase setup splits repo `AGENTS.md`
files from its shared skill:

|Kind|Where|Why|
|---|---|---|
|A repo's own internals (the toolbox skill, clipvault's skill)|In that repo (`.agents/skills/<name>/` + `.claude` link)|Docs change in the same PR as the code; cloud sessions and Copilot's coding agent only see the checkout|
|The owner's own cross-repo knowledge: how toolbox and clipvault fit together, personal conventions (trash never delete, PR-first, the docs writing rules), personal workflows (a `clean-slate` for `~/Developer/personal`)|A new personal repo, `agent-skills` (under the final username), symlinked into `~/.agents/skills` and `~/.claude/skills` by an `install.sh` like the purchase one|No single repo owns it; it should apply wherever the owner works, including a workspace opened on `~/Developer/personal`|
|Third-party skills: the 27 from `mattpocock/skills` (`tdd`, `pr`, `grilling`, `diff-review`, …), today vendored into toolbox and pinned in `skills-lock.json`|The ones the owner keeps, installed **globally** with the same `skills` CLI (`-g`), not copied into any repo. ⚠️ The owner reviews the 27 first; they may be overkill, so this could be a handful or none|Otherwise clipvault and browser-extensions each need another copy|

- The personal repo's `install.sh` copies the purchase one's linking (link each skill folder,
  skip a name that's already taken by something else, `--uninstall`) but **not** the launchd
  auto-update: the owner is its only user, so `git pull` is enough.
- **Done 2026-12-01:** the owner kept 8 (`tdd`, `diagnosing-bugs`, `grilling`,
  `writing-for-agents`, `wizard`, `handoff`, `prototype`, `wait-what`), installed globally with
  `npx skills add mattpocock/skills -g -a claude-code -a codex -s …`. The other 19 were judged
  overkill for solo personal repos (issue-tracker flows, routers, duplicates of built-ins, niche).
  Toolbox no longer vendors any of them, nor `skills-lock.json`.
- ⚠️ To check in 0a: whether a session opened on a parent folder (`~/Developer/personal`)
  loads a repo's own `.claude/skills/`. If not, the personal repo's `install.sh` also links
  each repo's skill globally, which leaves the skill itself in its repo.

### 0b. Repo cleanup (GitHub actions, no PR)

Checked 2026-12-01:

|Repo|Finding|Action|
|---|---|---|
|`cineshrink`, `pdf-reader`, `udemy-terraform-associate-2024`|Empty (≤ 3 KB)|Delete|
|`vscode-peacock`|Fork, 0 commits ahead of `johnpapa/vscode-peacock`, 212 behind|Delete|
|`angular-mydatepicker`|Fork with the owner's own commits (2020–21: renamed package and scope, "release v2.0") on `main` and `feat/angular-upgrade`; 4 open issues/PRs|Archive *(decided)*|
|`atshubh`|GitHub's unedited profile-README template|Delete. *Open question 9* on a `shubhs-dev/shubhs-dev` profile README|
|`algorithms`, `learning-docker`, `my-journey-with-graphql`, `learning-notes`, `simple-todo-app`|Learning and course work|Archive (read-only; reversible)|
|`firefox-extensions`|Already multi-extension; installed copies update from its raw URL|Rename to `browser-extensions`, then release each extension with the new `update_url` (see the cleanup section)|
|`hide-shorts`|MV3, last pushed 2022|`git subtree add` into `browser-extensions/hide-shorts/`, then archive (not delete) the old repo|
|`json-merge`|20 open PRs, all bots (depfu 15, dependabot 5)|Deleted by the owner (2026-12-02)|
|`inventory.html` in toolbox|Unrelated static page|Delete *(decided)*, in the 0a PR: the file, its README section and its mentions in the root doc. Git history keeps it|

Order: archive first, since it's reversible; rename and merge next; deletes last, each one
confirmed by the owner at the time. Deleting a repo can't be undone.

**Progress (2026-12-01):** archived `algorithms`, `learning-docker`, `my-journey-with-graphql`,
`learning-notes`, `simple-todo-app`, `angular-mydatepicker`. Deleted by the owner in the browser
(no `delete_repo` scope on the CLI token, which would also reach org repos): `cineshrink`,
`pdf-reader`, `udemy-terraform-associate-2024`, `atshubh`, `vscode-peacock`. json-merge's release
workflow removed.

**2026-12-02:** the username stays `shubhs-dev` for now (no name settled; a later rename costs one
more extension re-release plus a few URLs). `firefox-extensions` renamed `browser-extensions`
(the old raw `update_url` still answers through GitHub's redirect); `hide-shorts` moved in with its
history (`git subtree`), given the gecko settings, its placeholder popup dropped, the old repo
archived; every manifest points at the new `update_url`, and `epoch-converter` 1.0.1 /
`video-helper` 1.1.1 / `hide-shorts` 1.1.0 are signed and released (browser-extensions#2, #3),
after the owner accepted Mozilla's updated Add-on Distribution Agreement. Later the same day the
owner deleted `party-planner`, `macos-ai-menu` and `json-merge` in the browser. Active repos:
`toolbox`, `clipvault`, `browser-extensions`, `agent-skills`; everything else is archived.

## Step 1 in detail *(agreed 2026-12-01)*

Goal: clipvault runs from its own repo with **the same behaviour** as vidlib today: same page,
same CLI flags, same database (renamed), tests green. No FastAPI, no React and no login yet;
those are steps 2–3. Step 0a lands first, so the docs move as `reference/vidlib/`.

### What moves (surveyed at `eb3c4ea`)

|From toolbox|To clipvault|
|---|---|
|`src/toolboxcli/vidlib/` (14 modules, 7.4k lines of Python + 2.5k of HTML/CSS/JS)|`src/clipvault/`: a top-level package, so imports become `clipvault.db`, `clipvault.naming`, …|
|`src/toolboxcli/vidlib/data/web/`|`src/clipvault/data/web/` (package data)|
|`tests/test_vidlib_*.py` (12 files)|`tests/test_*.py`|
|vidlib's part of `tests/test_integration.py` (the `vidlib` and "web page" sections)|`tests/test_integration.py`|
|`conftest.py` helpers they use (`run_cli`, `make_video`, `clip`, `sandbox_env`, `needs`, `load_fixture`)|Copied: both repos' integration tests need them|
|`tests/fixtures/vidlib_titles.json`, `vidlib_parts.json`|`tests/fixtures/`|
|`.agents/skills/toolbox/reference/vidlib/` (from 0a)|`.agents/skills/clipvault/` (+ `.claude` link) and clipvault's `AGENTS.md`|
|README's vidlib section (~285 lines)|clipvault's `README.md`|
|pyright `strict` for `vidlib/naming.py`, `vidlib/parts.py`, `vidlib/core.py`|clipvault's `pyproject.toml`, same rules|

**Git history comes along:** `git filter-repo` on a fresh clone of toolbox, keeping only the paths
above (including the old `optimiselib/` and `videodownload/` paths, 61 commits), then renaming
the paths. So `git log`/`blame` in clipvault go back to the beginning. *(Decided.)*

### The rename (vidlib → clipvault)

|What|Old|New|
|---|---|---|
|Command|`vidlib`|`clipvault`|
|Env vars|`VIDLIB_GPU`, `VIDLIB_LIBRARY`|`CLIPVAULT_GPU`, `CLIPVAULT_LIBRARY` (old names still read, with a warning)|
|Database|`.vidlib.db` (+ `-wal`/`-shm`)|`.clipvault.db`, renamed on open as `.optimiselib.db` was|
|Lock|`.vidlib.lock`|`.clipvault.lock`; see ⚠️ below|
|Cache|`.vidlib-cache/`|`.clipvault-cache/`, renamed on open|
|Ignore marker|`.vidlib-ignore`|either name is honoured; new ones written as `.clipvault-ignore`|
|Partial copy|`.name.vidlib-partial`|`.name.clipvault-partial`; leftovers with the old suffix are cleaned up the same way|
|Page title, log lines, `--help`|vidlib|clipvault|

⚠️ **The lock is the trap.** An old `vidlib` holds `.vidlib.lock`; a new `clipvault` holding only
`.clipvault.lock` wouldn't see it, and two pipelines would encode and move the same files.
clipvault takes **both** locks while any old-named file is still around, and refuses if either
is held. Dropped in a later cleanup.

**Legacy imports:** the `.optimiselib.json` log, `.optimiselib.db` rename and
`.video-download-queue.json` import exist for libraries that were never opened since.
**Dropped** *(decided)*: the owner's one library was migrated long ago. Their code and tests are
removed in clipvault's first version, as a separate commit after the plain move so the move
itself stays a pure rename. The vidlib → clipvault rename is the only migration carried.

### What changes in toolbox (one PR, merged after clipvault works)

- Remove `src/toolboxcli/vidlib/`, its tests and fixtures, its README section, the
  `[project.scripts]` entry, `SCRIPTS` in `toolbox/cli.py`, the package-data line and the
  pyright strict entries. `tests/test_project.py` checks they agree.
- The README gets one line pointing to clipvault.
- Docstrings that mention vidlib (`addsub`, `prunelib`, `_common/handbrake.py`) say clipvault.
- Toolbox's `_common`, `concatvid` and HandBrake presets stay put; clipvault depends on them.

### The clipvault repo

- `shubhs-dev/clipvault` *(or the new username; see question 11)*, public like toolbox, MIT.
- `pyproject.toml`: `name = "clipvault"`, `requires-python = ">=3.11"`, dependencies
  `shubhs-toolbox` (git, pinned by `uv.lock`) and `rich`; `[tool.uv.sources]` points at
  `../toolbox` for local editing *(how to keep that out of the committed lock: settled when
  building it)*. ruff and pyright configured as in toolbox.
- CI *(decided, lean)*: one job on macOS (where it runs): ruff, pyright, pytest. No Windows or
  Linux runners and no Dependabot. Changes merge on local checks; CI on `main` is the safety
  net. HandBrakeCLI comes from Homebrew in that job if the encode tests need it. Its
  Windows-only code (`msvcrt` locking, `WSAEADDRINUSE`, `taskkill`, …) stays in the move
  untouched and is removed in a later cleanup, not as part of step 1.
- `uv tool install --managed-python -e .` installs `clipvault`; toolbox's commands aren't
  exposed by it (uv only links the main package's entry points), so the two installs don't
  clash.

### Cutover on the Mac *(done 2026-12-02 through step 7; step 8, Tailscale, deferred)*

The M4 goes straight to the released app (React page, login), so it installs a release wheel,
not the checkout.

1. Stop the running `vidlib` (Ctrl+C).
2. Back up the database: copy `.vidlib.db` (and `-wal`/`-shm` if present) out of the library.
3. Install clipvault (needs git, for the toolbox dependency):
   `uv tool install --managed-python https://github.com/shubhs-dev/clipvault/releases/download/v0.1.1/clipvault-0.1.1-py3-none-any.whl`
   (or the newest release).
4. `clipvault -k`: set the web page's password (the page won't start without one).
5. `clipvault <library> -n`: a dry run on an in-memory copy; nothing is renamed. Check the library
   parses and syncs as before.
6. `clipvault <library>`: renames the old files on open (under the lock), then runs as vidlib
   did. Open `http://localhost:8642` on the Mac and log in.
7. **Straight away:** merge toolbox's removal PR (toolbox#71), then
   `uv tool install --managed-python -e . --reinstall` in toolbox so `vidlib` disappears from
   `PATH`. ⚠️ Don't run any `vidlib` command between steps 6 and 7: an old `vidlib -l`/`-A`
   would create a fresh empty `.vidlib.db`, sync the library into it, and make clipvault warn on
   every start (nothing is lost, but the rollback rename would then collide with it).
8. Tailscale (once): install it on the M4 and the phone, switch on MagicDNS and HTTPS
   certificates in the admin console, run `tailscale serve --bg 8642`, and add the Mac's
   `ts.net` name to clipvault's allowed hosts (`-E NAME`, `CLIPVAULT_HOSTS`, or `"hosts"` in
   `~/Library/Application Support/clipvault/config.json`). Then from the phone, `/api/me` must
   say `local: false`; if it says `true`, stop and investigate (Open/Reveal would be allowed
   remotely).
   ⚠️ Use `tailscale serve`, **never `tailscale funnel`** (Funnel puts the page on the public
   internet; clipvault refuses Funnel-forwarded requests, but don't rely on that). Restart
   clipvault after adding the host name.

Final review (Opus, 2026-12-02, clipvault#13 → v0.1.1): fixed an uncapped request body, a tailnet
client posing as `localhost` (local now also requires no `X-Forwarded-*` headers), Funnel
requests, and `-u` installing any URL the API named. Verdict: safe over `tailscale serve` on a
tailnet of the owner's own devices.

Later updates: `clipvault -u` (or `-u VERSION` to go back), then Ctrl+C and rerun clipvault in its
terminal. Flags to know: `-P` is `--port`, `-k` sets the password, `-u` updates, `-V` prints the
version.

Rollback: until step 7, `vidlib` still exists. Stop clipvault cleanly (Ctrl+C) first, then
rename `.clipvault.db` back to `.vidlib.db` **together with** `.clipvault.db-wal`/`-shm` if they
exist (renaming only the main file after a crash loses the WAL's commits), and the cache folder.
The schema is unchanged (v7), so vidlib reads it. Step 2's backup is the last resort.

Reviewed 2026-12-01 (Opus): the files are only renamed by a locked pipeline run (read-only
commands use the old-named file where it is), sidecars move before the main file, and the
startup sweep leaves `.vidlib-partial` files written in the last 15 minutes alone
(clipvault#2).

### Done when

- clipvault's test suite is the old vidlib tests, all passing, with only the renames changed.
- On the Mac: the page, a download, an encode, a rename, Review and a merge all work against
  the real library after cutover.
- Toolbox's CI is green without vidlib; `toolbox` lists no `vidlib`.

## Step 2 in detail *(agreed 2026-12-01)*

Goal: clipvault runs on the Mac in a terminal, as today, reachable from the owner's other
devices behind a login, still serving **today's plain page unchanged**. The React page is step 3.

### Findings (vidlib's server at `0fa9e53`)

- `server.py` (497 lines): stdlib `ThreadingHTTPServer`, about 30 routes under `/api/`, SSE on
  `/api/events` every `EVENT_INTERVAL` (0.25 s), static page from package data, port 8642 with
  fallback (`PORT_TRIES`). The pipeline loop owns the main thread; the server runs in threads.
- Security today: Host must be `127.0.0.1`/`localhost`, a foreign Origin is refused, every
  write takes a JSON body.
- ⚠️ "Open" and "Reveal" in the Library tab run macOS `open` **on the Mac**. From a phone, the
  video would start playing on the Mac's screen.

### 2a. FastAPI in place of `http.server`

- `server.py` becomes a FastAPI app served by uvicorn, with **the same routes and JSON**, so
  `app.js` keeps working untouched. New dependencies: `fastapi`, `uvicorn`.
- Route handlers are plain `def` (FastAPI runs them in a thread pool), so the existing locks
  (`DownloadManager`, `Library`) keep working as they are; no async rewrite.
- uvicorn runs in a background thread; the pipeline keeps the main thread, as today.
- SSE: a `StreamingResponse` with the same throttle.
- The Host/Origin/JSON checks become middleware, with the allowed hosts from configuration.
- `tests/test_web.py` switches to FastAPI's `TestClient` where it doesn't need a real socket.
- The OpenAPI schema now exists (`/openapi.json`); step 3 generates the typed client from it.

### 2b. Login (single user)

- `clipvault -P/--set-password` asks for a password twice and stores an **scrypt** hash
  (`hashlib.scrypt`, stdlib) in the config file.
- The config and the sessions live in `~/Library/Application Support/clipvault/`, **not on the
  library disk**: logging in must work while the disk is unplugged, and the library's files
  shouldn't hold credentials.
- Logging in sets a random session token in a cookie (`HttpOnly`, `Secure` when served over
  HTTPS, `SameSite=Strict`, 30 days, renewed on use). Only the token's hash is stored, so the
  sessions file is useless if copied. A Logout button ends it.
- Wrong passwords slow down: a growing delay per client after a few failures (in memory).
- Every route needs a session except the login page, its POST and the page's static files.
- **Required everywhere, the Mac included** *(decided)*. Behind `tailscale serve` every request
  arrives from `127.0.0.1`, so "skip the login on localhost" would skip it for the whole
  tailnet; the `Host` header can't stand in, because the client sets it.

### 2c. Reaching it: Tailscale and the LAN

**Decided: Tailscale only.** (The owner's habit was `http://<mac>.local:<port>` with Jellyfin,
which isn't installed now; clipvault can trash and rename files, so it gets no plain-HTTP LAN
exposure. A future Jellyfin may still use `.local` for TVs; that's a separate decision.)

- clipvault binds to `127.0.0.1` only. `tailscale serve --bg 8642` publishes it at
  `https://<mac>.<tailnet>.ts.net` with a real certificate. Tailscale connects devices directly
  when they're on the same Wi-Fi, so at home it's still local-speed.
- Every device that uses it needs the Tailscale app; in return there's no plain HTTP anywhere,
  no LAN exposure, no macOS firewall prompt, and the cookie can be `Secure`.
- Allowed hosts: `localhost`, `127.0.0.1`, and the `ts.net` name (configuration).
- Set-up (once): Tailscale on the M4 and on each phone/laptop that uses clipvault; HTTPS
  certificates and MagicDNS switched on in the tailnet's admin console; `tailscale serve`
  configured to persist across reboots. Tailscale isn't installed anywhere yet.
- Rejected: plain HTTP on the LAN via `.local` (password and session over Wi-Fi unencrypted,
  the app open to every device at home, a macOS firewall prompt).

### 2d. Running it: in a terminal, as today *(decided)*

No launchd and no background service: the owner starts `clipvault <library>` in a terminal on
the M4, as with vidlib. So nothing changes here: the rich `Live` display stays, a missing library
folder at start-up still exits with an error, and Ctrl+C stops it.

- `tailscale serve --bg` keeps the `ts.net` address up on its own; while clipvault isn't
  running, that address answers with an error.
- ⚠️ A MacBook sleeps when idle; `caffeinate -i` only holds it awake while there's work, so the
  page can become unreachable while clipvault is idle. To check on the M4: its sleep settings
  (with Jellyfin gone, nothing else is keeping it awake). If that bites, clipvault's
  `caffeinate` can hold the Mac awake for as long as clipvault runs, not only while it works.

### 2e. Open and Reveal from another device *(decided)*

Off the Mac (the `Host` header is the `ts.net` name rather than `localhost`; good enough for
choosing a button, since it's behind the login), **Open becomes Download**: a route that streams
the file to the viewing device with HTTP `Range` support (FastAPI's `FileResponse`), so a phone
can play it in the browser and seek. The server also refuses Open for a non-`localhost` Host.
Like every Library action, Download takes a root-relative path and first checks the database
knows it (`_known`), so it can't serve a file outside the library. **Reveal in Finder** is
shown only on the Mac. Whether a given file plays in the browser depends on its codec and
container (HEVC in MKV mostly won't); Download still saves it.

### Done when

- From a phone on the tailnet: log in, paste a download, watch it progress, rename a video,
  decide a Review item, watch a merge, play a library video through Download; the page is today's, unchanged.
- From another website in the logged-in browser, a write request is refused.
- The web and pipeline tests pass.

## Step 3 in detail *(agreed 2026-12-01)*

Goal: the page is rebuilt in React + Vite + TypeScript + shadcn/ui, one tab at a time, with the
old page working until the last tab is done. The backend (step 2) doesn't change, apart from
serving the new page and anything a screen turns out to need.

### Findings (the current page at `ab02cbc`)

- `index.html` 356 lines, `app.css` 384, `app.js` 1,733: about 80 functions, one `fetch`
  wrapper, one `EventSource` on `/api/events`, hash routing (`#downloads`, `#library`,
  `#review`).
- **Downloads** (lines 22–639): the add form (title → segment roles, people/collection
  autocomplete, pills, bulk paste), the queue (rows updated in place, keyed by id), the
  pipeline panel (pause/stop/resume, current file, batch).
- **Library** (640–1417): filters (person, collection, search, sort, tags), the grid with
  thumbnails and hover filmstrips, the Duplicates view, parts of one video, the merge screen,
  the one-video dialog (rename, trash, open/download).
- **Review** (1418–1547): parked files against their library copies; new / old / both.

### Layout in the clipvault repo

```
frontend/                  # the React app; its own package.json, no Python inside
  src/api/schema.d.ts      # generated from /openapi.json (openapi-typescript), committed
  src/api/client.ts        # openapi-fetch + TanStack Query hooks
  src/components/ui/       # shadcn components, copied in and owned
  src/routes/              # downloads/, library/, review/, login
src/clipvault/data/web/    # today's page while it exists; the built app lands in data/app/
```

- **Routing:** TanStack Router, or React Router (picked when building). URLs become real
  paths (`/library?person=…`), so a filtered view can be bookmarked.
- **Server state:** TanStack Query for API calls; one `useEvents()` hook owns the
  `EventSource` and writes each SSE update into the Query cache, so a download row re-renders
  alone (the same "update in place, never rebuild" rule the current page follows, because a
  button replaced mid-click gets no click).
- **Typed API:** `npm run api` regenerates `schema.d.ts` from the backend, and `npm run check`
  (run locally before merging) fails if the committed file is stale, so a backend change can't
  silently break the page.
- **Phone-first layout:** the page will be used from a phone over Tailscale, so every screen is
  designed for a narrow screen first. The filmstrip's hover becomes tap-and-drag on touch.
- **Dark mode** follows the device, with a toggle.
- **The page still holds no naming logic** (the existing rule): the naming form posts to
  `/api/name` and renders the answer.

### Migration: all at once *(decided)*

The owner chose one switch over side by side.

1. The new app is built against the dev library (below) while the M4 keeps running the old page
   at `/`, untouched. Nothing on the server changes until the switch.
2. Build order for review and sanity, not for shipping: **Review** first (the smallest; proves the
   stack end to end), then **Library**, then **Downloads** (the naming form is the trickiest
   screen). Each lands on clipvault's `main` behind no flag, since the server only installs
   releases (question 19) and no release ships the new app until the switch.
3. **The switch** is one release: `/` serves the new app, the old `data/web/` and its
   Playwright smoke test are deleted.
4. Rollback is installing the previous release, which still has the old page.

### Building and shipping the page

*(Open question 19.)* The page has to be built (Vite) before the server can serve it. Options:

|Option|How the M4 gets the built page|Node on the M4?|
|---|---|---|
|**A. Build on install**|`git pull`, `npm ci && npm run build`, restart clipvault|Yes|
|**B. CI builds a release (recommended)**|CI builds the page into the wheel on each tagged release; the M4 runs `uv tool install` from the release (a `clipvault -u/--update` command can wrap it), then clipvault is restarted|No|
|C. Commit the built files|`git pull`, restart|No, but every PR carries minified bundle diffs|

Development happens on whichever Mac; with B, the server Mac only ever installs releases, which
also makes rollbacks "install the previous release".

**Decided: B, releases from CI.** Details:

- Tags `vX.Y.Z` on clipvault's `main` trigger a release workflow: `npm ci && npm run build`
  into `src/clipvault/data/app/`, then `uv build`, then a GitHub release with the wheel attached.
- `clipvault -u/--update [VERSION]` (`-U` is `--unnamed`) installs the latest (or a given) release's wheel with
  `uv tool install --managed-python --force <wheel URL>`; the owner then restarts clipvault in its
  terminal. No `gh`
  needed while the repo is public.
- ⚠️ `uv tool install` from a wheel ignores `uv.lock`, so the toolbox dependency must be pinned
  **in `pyproject.toml` itself** (`shubhs-toolbox @ git+https://github.com/<user>/toolbox@<tag or
  commit>`), not only in the lock. Toolbox gets tags too, so the pin reads as a version.
- Steps 1 and 2 still install from the checkout (`uv tool install -e`), since the old page needs
  no build. The M4 moves to releases at step 3's switch, or earlier if convenient.

### Frontend conventions *(decided 2026-12-01; go into clipvault's `AGENTS.md`)*

shadcn was misused in an earlier project, so these are rules, not suggestions:

- Latest versions, checked with `npm view` when installing. TypeScript stays on the newest
  version typescript-eslint supports (6.0 at the time of writing).
- shadcn only through its CLI (`npx shadcn@latest init`/`add`), style `base-nova` (Base UI). Never
  the old `shadcn-ui` package, never hand-copied components. `src/components/ui/*` stays as
  generated; app components compose them. `cn` comes from shadcn's `cn` package via
  `src/lib/utils.ts`.
- Theme only through shadcn's CSS variables (`bg-background`, `text-muted-foreground`, …); no
  hard-coded colours. Dark mode is the `.dark` class (next-themes, following the device).
- Base UI's `render` prop (`<Button render={<Link to=… />}>`) instead of Radix's `asChild`; no
  `<a><button>` nesting.
- Every Dialog/Sheet has a title (visually hidden if needed). Toasts with `sonner`. Forms with
  shadcn's `Field` + react-hook-form `Controller` + zod (`shadcn add form` doesn't exist in this
  style).
- React 19 idioms: function components, no `React.FC`/`defaultProps`/`forwardRef` in app code, no
  `useEffect` for data fetching (TanStack Query), StrictMode on.

### Step 2 API changes the frontend needs *(found by the scaffold)*

- `GET /api/me` (logged in or not), since an `EventSource` can't see a 401.
- One identity for videos across routes (today some take `id`, others `path`).
- Typed response models for today's loose dicts (`Pipeline.current`, `recent`, `settings`),
  declared error responses (`{error}` with 404/409/500), binary responses for thumbnails/strips.
- Optional, later: per-row SSE events instead of the full state every 0.25 s.

### Developing without the real library

The real library lives on the M4's disk; development may happen on another Mac. A
`scripts/dev-library` command creates a small fake library (ffmpeg-generated clips with
realistic names, a few duplicates, parts and a Review item) so every screen has something to
show. `npm run dev` runs Vite with a proxy to a local clipvault on that library.

### Tests

- **Vitest** + Testing Library for components with logic (the naming form's role handling,
  the filters).
- **Playwright** end to end against a real clipvault on the dev library, run **locally**, not in
  CI: log in, add a download (fake `yt-dlp`, as the current web tests do), rename, decide a
  Review item.
- Backend API tests stay in pytest.

### Done when

- All three tabs work in the new app on a phone and on the Mac, against the real library.
- `/` serves the new app; the old `data/web/` is gone.
- Locally: typecheck, lint, Vitest, Playwright and the stale-schema check pass. CI runs the
  fast ones (typecheck, lint, Vitest, pytest) on macOS.

## Open questions (for the owner)

Step 0:

7. ~~**Root doc**~~ `AGENTS.md` is the real file; `CLAUDE.md` is `@AGENTS.md`. **Settled.**
8. ~~**`angular-mydatepicker`**~~ Archive (it carries the owner's own 2021 work). **Settled.**
9. **Profile README:** waits on the username (question 11). Delete `atshubh` either way; a
   profile README repo is created under the final name.
11. **A new GitHub username?** The owner wants one but hasn't found a name. ⚠️ Decide before
   the steps that write the username into URLs: GitHub redirects old URLs after a rename only
   until someone else claims the old name. Things that embed `shubhs-dev`:
   - the extensions' `update_url` and `updates.json` links (already changing in 0b, so the
     rename should land first and the extensions be re-released once, not twice);
   - clipvault's git dependency on toolbox (step 1);
   - git remotes on the Mac and the Windows PC, `README` install instructions and badges;
   - the package metadata URLs in `pyproject.toml`.
   If no name is found by 0b, the rename is skipped and its cost is that list, redone later.
   Brainstormed 2026-12-01, still undecided. Name-based only (the account is used for work too),
   so easy to read in lowercase URLs. Shortlist (free on 2026-12-01): `shubhanshu-aggarwal`,
   `shubhanshua`, `shubhanshuaggarwal`, `shubh-a-dev`. Ruled out: "shubh + word" taglines
   (`shubhmade`, `shubhbuilder`, …) and names too close to the active `Shubh-Aggarwal` account.
   Keeping `shubhs-dev` is a fine outcome. **Decide before 0b's extension re-release.**
10. ~~**`inventory.html`**~~ Delete it. **Settled.**

Step 1:

12. ~~**Keep git history?**~~ Yes, via `git filter-repo`. **Settled.**
13. ~~**Legacy migrations**~~ Dropped. **Settled.**
14. ~~**CI platforms**~~ macOS + Linux. **Settled.**

Step 2:

15. ~~**Login on the Mac itself**~~ Required everywhere (Tailscale makes every request local). **Settled.**
16. ~~**Reaching it**~~ Tailscale only. **Settled.**
17. ~~**Open/Reveal remotely**~~ Off the Mac, Open becomes Download (streamed, with seeking); Reveal is Mac-only. **Settled.**

Step 3:

18. ~~**Migration**~~ All at once, in one release. **Settled.**
19. ~~**Shipping the built page**~~ Releases from CI; the M4 installs wheels. **Settled.**

Settled:

1. ~~**The server**~~ The M4 MacBook, with 3 external HDDs. See section 4. **Settled.**
2. ~~**Encoding**~~ Stays on the Mac, which is the server. **Settled.**
3. ~~**Access**~~ LAN + Tailscale, with a single-user password login. See section 4.
   **Settled.**
4. ~~**Frontend**~~ React + Vite + TS + shadcn/ui. See section 2. **Settled.**
5. **Repos:** `clipvault` (new repo, command renamed too); `cineshrink` deleted; the rest of
   the cleanup table confirmed; `firefox-extensions` → `browser-extensions`; clipvault depends
   on toolbox from git (option A, section 2). **Settled.**
6. **Docs skill:** ~~which project has the skill to copy?~~ `collect-purchase-platform`;
   see section 1. ~~(a) where the skill lives~~ `.agents/skills/toolbox/` + `.claude` symlink.
   ~~(b) timing~~ docs first, before the vidlib split. **Settled.**

When these are answered, turn this file into the agreed plan and start on step 0.
