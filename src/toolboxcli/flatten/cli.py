"""
flatten — Recursively move all files from subdirectories into the current directory.

Scans all subdirectories under the current directory and moves every file
up into the directory where the command was invoked. Empty subdirectories
are removed after flattening.

OS junk/metadata files (.DS_Store, ._* AppleDouble files, Thumbs.db,
desktop.ini, .localized) are sent to the trash instead of being moved,
falling back to a permanent delete if no trash mechanism is available
(e.g. a network volume with no .Trashes support).

When a filename conflict occurs (and --yes is not set), you are prompted
with size, modification time, and path info for both files so you can
decide whether to replace.

Usage:
    flatten [options]

Examples:
    flatten -n    # dry run: show what would move
    flatten       # prompt on each filename conflict
    flatten -y    # replace conflicting files without asking
"""

from __future__ import annotations

import argparse
import os
import shutil
from datetime import datetime
from pathlib import Path

from toolboxcli._common.confirm import confirm
from toolboxcli._common.console import console, info, ok, warn
from toolboxcli._common.humanize import human_size
from toolboxcli._common.trash import move_to_trash

JUNK_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", ".localized"}


def is_junk(p: Path) -> bool:
    return p.name in JUNK_NAMES or p.name.startswith("._")


def file_info(p: Path) -> str:
    st = p.stat()
    mod = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    return f"{mod}  ({human_size(st.st_size)})"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flatten",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-y", "--yes", action="store_true", help="Replace all conflicting files without prompting")
    parser.add_argument("-n", "--dry-run", action="store_true", help="Show what would be moved without making changes")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    dest = Path.cwd()
    info(f"Scanning subdirectories of {dest} …")

    files = sorted(p for p in dest.rglob("*") if p.is_file() and p.parent != dest)

    moved = replaced = skipped = junk_deleted = failed = 0
    replace_all = args.yes

    for src in files:
        if is_junk(src):
            if args.dry_run:
                info(rf"\[dry-run] Would delete junk: {src}")
            else:
                try:
                    move_to_trash(src)
                    junk_deleted += 1
                except (OSError, RuntimeError) as exc:
                    # Junk files are disposable OS noise, not user data — if trash
                    # isn't available (e.g. a network volume with no .Trashes),
                    # deleting outright is safe rather than leaving them behind.
                    try:
                        src.unlink()
                        junk_deleted += 1
                        warn(f"Trash unavailable for {src.name} ({exc}) — deleted permanently instead")
                    except OSError as exc2:
                        warn(f"Could not delete junk {src}: {exc2}")
                        failed += 1
            continue

        dest_file = dest / src.name

        if args.dry_run:
            if dest_file.exists():
                warn(rf"\[dry-run] Would conflict: {src}")
            else:
                info(rf"\[dry-run] Would move: {src}")
            continue

        if not dest_file.exists():
            try:
                shutil.move(str(src), str(dest_file))
                moved += 1
            except OSError as exc:
                warn(f"Could not move {src}: {exc}")
                failed += 1
            continue

        if replace_all:
            try:
                shutil.move(str(src), str(dest_file))
                replaced += 1
            except OSError as exc:
                warn(f"Could not move {src}: {exc}")
                failed += 1
            continue

        console.print()
        console.print(f"[bold]Conflict:[/bold] [yellow]{src.name}[/yellow]")
        console.print(f"  [cyan]Existing:[/cyan] {dest_file}")
        console.print(f"           {file_info(dest_file)}")
        console.print(f"  [cyan]Incoming:[/cyan] {src}")
        console.print(f"           {file_info(src)}")

        reply = confirm("Replace?", choices="yna")
        if reply == "a":
            replace_all = True
            reply = "y"
        if reply == "y":
            try:
                shutil.move(str(src), str(dest_file))
                replaced += 1
            except OSError as exc:
                warn(f"Could not move {src}: {exc}")
                failed += 1
        else:
            skipped += 1

    if not args.dry_run:
        for dirpath, _dirnames, _filenames in os.walk(dest, topdown=False):
            d = Path(dirpath)
            if d == dest:
                continue
            try:
                if not any(d.iterdir()):
                    d.rmdir()
            except OSError:
                pass

    console.print()
    if args.dry_run:
        info(f"Dry run complete. {len(files)} file(s) found in subdirectories.")
    else:
        ok(
            f"Done. {moved} moved, {replaced} replaced, {skipped} skipped, "
            f"{junk_deleted} junk file(s) deleted"
            + (f", {failed} failed" if failed else "") + "."
        )
        remaining = sum(1 for d in dest.rglob("*") if d.is_dir())
        if remaining:
            warn(f"{remaining} non-empty subdirectory(ies) remain.")


if __name__ == "__main__":
    main()
