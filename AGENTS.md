# toolbox

CLI tools for media processing, file organisation and game modding: one Python distribution
(`shubhs-toolbox`, importable as `toolboxcli`) installed with uv. Every command in
`[project.scripts]` (19, from `addsub` to `wallready`) becomes a real executable on `PATH`,
identically on Windows (Git Bash/MSYS2, the main platform) and macOS. Tests are pytest, in `tests/`.

> Changing a command's behaviour, encoding, naming or file handling? Load the **`toolbox`** skill.

The video library app (`vidlib` until December 2026) lives in its own repo,
[clipvault](https://github.com/shubhs-dev/clipvault), and depends on this package from git. ⚠️ What
it imports is an API: `_common` (`console`, `trash`, `tooling`, `handbrake`, `ffprobe`,
`progress`, `humanize`, `pathsafe`, `confirm`), `concatvid` (run as `python -m
toolboxcli.concatvid.cli`, plus `concatvid.core`'s checks) and the HandBrake presets. A breaking
change to any of them needs clipvault's pin bumped in the same sitting: tag a new toolbox version
(`vX.Y.Z`, matching `version` in `pyproject.toml`), point clipvault's `pyproject.toml` dependency
at that tag (`…/toolbox@vX.Y.Z`; wheel installs ignore its `uv.lock`), then run
`uv lock --upgrade-package shubhs-toolbox` there.

## Commands

```bash
uv tool install --managed-python -e . --reinstall   # install; again after pyproject.toml changes (deps, entry points), not after source edits
uv run python -m toolboxcli.<script>.cli --help     # run from source with the project's .venv
uv run ruff check src tests                         # all three must pass before a commit
uv run pyright
uv run pytest
# Smoke-test the *installed* commands after changing entry points (tests already run every --help from source):
for cmd in $(uv run python -c "import tomllib;print(*tomllib.load(open('pyproject.toml','rb'))['project']['scripts'])"); do
  $cmd --help > /dev/null || echo "FAILED: $cmd"; done
```

## CI

`.github/workflows/ci.yml`: ruff + pyright, and pytest on Windows × Python 3.14 for a PR; on
`main`, pytest on Ubuntu and Windows × 3.11 (the `requires-python` floor) and 3.14 (what
`uv tool install --managed-python` picks). No test needs ffmpeg or HandBrakeCLI, so CI installs
neither. Never skip or disable a test to get green.

- `requires-python` is the oldest Python still in support (3.11, EOL October 2027); uv installs
  its own newer Python, so raising the floor costs users nothing.
- Dependabot opens one grouped PR a month for each ecosystem (`uv`, `github-actions`) with its
  minor and patch updates, after a 7-day cooldown; security updates come at once. CI's
  `merge-dependabot` job merges a minor or patch PR once `lint` and `test` pass; major updates
  wait for the owner. ⚠️ It merges with `GITHUB_TOKEN`, so no CI run starts on `main`: Ubuntu
  and Python 3.11 first see the update at the next push.
- ruff is a linter only. ⚠️ No `ruff format`: it would explode the paired argument layout
  (`"-o", template,` on one line) that keeps subprocess command lists readable. The rule set
  is correctness-focused (`E W F B I UP PLE`); add no complexity/style families without a reason.

## Types

pyright is **basic** over `src/` and **strict** for `*/core.py` (the I/O-free parsing and
decision logic, where full types are cheap).
`pythonVersion = "3.11"`, so a stdlib call newer than 3.11 is flagged. Annotate ffprobe/JSON
payloads `dict[str, Any]` / `list[dict[str, Any]]`, not bare `dict` (strict reports it as
unknown). When pyright can't see an invariant (e.g. `plan` is only None in a dry run), narrow
with an `assert` that states it, never `# type: ignore`.

## Tests

- `tests/fixtures/*.json` are real-world inputs → expected results (`jellyname`, `kavitaname`). A new pattern gets a fixture row, not reasoning about the
  regexes in isolation. Fixtures pin current behaviour: a wrong-looking row is a bug to fix in
  the code (then the row), never a row to delete.
- The tests are unit tests over the parsers, `_common` and the pure `core.py` logic, plus
  `test_project.py` (every command's `--help`, and the three script lists agreeing). Nothing runs
  ffmpeg or HandBrake; end-to-end encode tests live in clipvault.

## Package layout

```
src/toolboxcli/
├── _common/                   # shared modules, used by every script (map below)
├── <name>/cli.py              # one package per command; main() is the [project.scripts] entry point
├── <name>/core.py             # concatvid cybermod downscalevid jellyname kavitaname prunelib wallready
├── compressvid/data/handbrake-presets/*.json   # package data, also used by clipvault
└── mergemanga/data/volume_map.json             # package data
```

`cli.py` holds argparse wiring, filesystem I/O and subprocess calls; logic that outgrows
parse-and-dispatch goes in `core.py`. Package data is declared in
`[tool.setuptools.package-data]` and read with `importlib.resources.files(...)`; ⚠️ never
`Path(__file__)`-relative, which points into site-packages once installed.

## `_common` map

|Module|Use it for|
|---|---|
|`console.py`|`console`, `info/ok/warn/error`, `die`: all user-facing output (no raw `print`/ANSI)|
|`trash.py`|`move_to_trash(path)`: the one Trash/Recycle Bin (send2trash, then an OS fallback)|
|`output.py`|`is_same_file`, `check_output_path`, `atomic_output`: one-input-one-output writes|
|`streams.py`|`keep_all_streams_args`, `main_video_streams`: explicit `-map`s that keep every track|
|`ffprobe.py`|`probe(path)`, `bit_depth(pix_fmt)`|
|`confirm.py`|`confirm(prompt, choices, default)`: single-keypress prompt, `input()` without a tty|
|`humanize.py` / `progress.py`|`human_size(n)` / rich `spinner()` and `bar()` factories|
|`tooling.py`|`require_tool`, `detached_kwargs`, `terminate_tree`|
|`handbrake.py`|Presets, `transcode()`, `available_encoders()`, `wait_stable()` (compressvid, clipvault)|
|`encoders.py`|ffmpeg GPU/CPU encoder selection by probe (downscalevid, concatvid)|
|`images.py` / `pathsafe.py`|Image extensions and aliases / `sanitize_for_path` (Windows-illegal characters)|

## When modifying scripts

- Reuse `_common`; when the same logic appears in two scripts, extract it there.
- The module docstring is the `--help` text (`description=__doc__`, `RawDescriptionHelpFormatter`):
  keep it in sync with the flags. Every flag has a short and a long form.
- No new third-party dependencies without a clear reason; external binaries go through `require_tool()`.
- Adding or removing a script: update `[project.scripts]`, `toolbox/cli.py`'s `SCRIPTS` and the
  README's scripts table together (`tests/test_project.py` fails when they drift).
- Test on Windows (Git Bash) where possible. CI's Windows runs use PowerShell, so single-keypress
  prompts and live progress under mintty still need a manual check.

## Git workflow

Standing permission from the repo owner, no need to ask each time:

- Finished change → commit on a feature branch (never on `main`), push, open a PR.
- Review the PR's diff yourself: correctness, these docs' conventions, docstring/`--help`
  accuracy, the smoke test. Push fixes to the same branch.
- Merge as soon as the review is clean and ruff, pyright and pytest pass **locally**; don't wait
  for CI. CI on `main` is the safety net: if it goes red, fix forward with a new PR straight away.
- Don't merge with an unresolved problem, or with something unverified that matters for safety
  (a change that could delete or overwrite user files): report it and leave the PR open.

## Writing these docs (this file and `.agents/skills/toolbox/`)

- Current facts only: no change narration ("now", "no longer", "used to", "previously").
- Code wins: verify claims, recount numbers, treat absolutes ("only", "every", "never") as suspect.
- Keep the *why* behind decisions; drop sentences that only restate the code. Tables in
  compact `|a|b|` form for structured facts; ⚠️ marks traps.
- Never renumber `reference/gotchas.md` sections: other docs cite them as `§N`. Add new ones at the end.
- Docs change in the same PR as the code they describe. `CLAUDE.md` is only `@AGENTS.md`;
  `.github/copilot-instructions.md` only points here.
