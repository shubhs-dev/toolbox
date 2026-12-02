"""
toolbox — List all custom scripts in this repo with a brief description of each, or show
one command's examples.

Usage:
    toolbox [NAME]

With a NAME, prints that command's description and its Examples section; the full flag
list is `NAME --help`.

Examples:
    toolbox                  # every command
    toolbox compressvid      # what compressvid does, and example invocations
    toolbox check-deps
"""

from __future__ import annotations

import argparse
import difflib
import importlib
import textwrap

from rich import box
from rich.table import Table

from toolboxcli._common.console import console, die

SCRIPTS = [
    ("addsub", "Merge a subtitle file into a video (soft-mux or hard-burn) via ffmpeg"),
    ("autosub", "Auto-match subtitle files to videos by episode code and run addsub"),
    ("check-deps", "Scan subdirectories for specific npm package versions"),
    ("compressvid", "Watch a folder for videos and transcode them with HandBrake; keeps the smaller copy"),
    ("concatvid", "Join videos end to end with ffmpeg — listed files or numbered parts in a folder"),
    ("convertimg", "Batch-convert all images in the current folder to a target format via ImageMagick"),
    ("cutvid", "Trim a video to a start/end time using ffmpeg (stream-copy or re-encode)"),
    ("cybermod", "Extract and install Cyberpunk 2077 mods from zip/rar/7z archives"),
    ("downscalevid", "Reduce a video's resolution using ffmpeg, GPU-accelerated when available (never upscales)"),
    ("finddupes", "Find duplicate filenames across a directory tree"),
    ("flatten", "Move all files from subdirectories up into the current directory"),
    ("flipvid", "Flip a video horizontally or vertically using ffmpeg"),
    ("jellyname", "Rename and organize media files into a Jellyfin-compatible folder structure"),
    ("kavitaname", "Rename manga/manhwa/book files for Kavita server compatibility"),
    ("mergemanga", "Merge One Piece chapter CBZ files into volume CBZ files with metadata"),
    ("prunelib", "Review the biggest, oldest or least-watched videos in a library and delete the ones you pick"),
    ("sortmedia", "Move video files into folders based on the camelCase type tag in each filename"),
    ("toolbox", "List all custom scripts with a brief description, or show one command's examples (this script)"),
    ("wallready", "Prepare a folder of images for wallpaper use: JPG, downscaled and centre-cropped to 4K"),
]


EXAMPLES_HEADING = "Examples:"


def package_for(name: str) -> str:
    """The toolboxcli package behind a command (`check-deps` lives in `checkdeps`)."""
    return name.replace("-", "")


def examples_for(name: str) -> str:
    """The body of the `Examples:` section in a command's module docstring, dedented."""
    module = importlib.import_module(f"toolboxcli.{package_for(name)}.cli")
    doc = module.__doc__ or ""
    _, found, section = doc.partition(f"\n{EXAMPLES_HEADING}\n")
    if not found:
        return ""
    return textwrap.dedent(section).strip("\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="toolbox",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("name", nargs="?", metavar="NAME", help="Command to show examples for")
    return parser


def show_command(name: str) -> None:
    descriptions = dict(SCRIPTS)
    if name not in descriptions:
        close = difflib.get_close_matches(name, descriptions, n=3)
        hint = f" Did you mean: {', '.join(close)}?" if close else " Run `toolbox` to list them."
        die(f"Unknown command {name!r}.{hint}", code=2)
    console.print()
    console.print(f"{name} — {descriptions[name]}", markup=False, highlight=False)
    console.print()
    console.print(EXAMPLES_HEADING, markup=False, highlight=False, style="bold")
    console.print(textwrap.indent(examples_for(name), "  "), markup=False, highlight=False)
    console.print()
    console.print(f"Full options: {name} --help", markup=False, highlight=False)
    console.print()


def main() -> None:
    args = build_parser().parse_args()
    if args.name:
        show_command(args.name)
        return

    table = Table(title="Toolbox — Custom Scripts", box=box.ROUNDED, title_style="bold yellow")
    table.add_column("Script", style="green")
    table.add_column("Description")
    for name, desc in SCRIPTS:
        table.add_row(name, desc)

    console.print()
    console.print(table)
    console.print()


if __name__ == "__main__":
    main()
