"""`toolbox NAME`: every command documents examples, and the examples use real flags."""

from __future__ import annotations

import importlib
import re
import shlex
import tomllib
from pathlib import Path

import pytest

from toolboxcli.toolbox import cli as toolbox_cli
from toolboxcli.toolbox.cli import SCRIPTS, examples_for, package_for

ROOT = Path(__file__).resolve().parent.parent
ENTRY_POINTS: dict[str, str] = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
NAMES = [name for name, _ in SCRIPTS]


def _example_lines(name: str) -> list[str]:
    return [line for line in examples_for(name).splitlines() if line.strip()]


@pytest.mark.parametrize("name", NAMES)
def test_package_matches_entry_point(name):
    assert ENTRY_POINTS[name].startswith(f"toolboxcli.{package_for(name)}.cli:")


@pytest.mark.parametrize("name", NAMES)
def test_docstring_has_examples_last(name):
    doc = importlib.import_module(f"toolboxcli.{package_for(name)}.cli").__doc__ or ""
    assert "\nExamples:\n" in doc
    after = doc.split("\nExamples:\n", 1)[1]
    assert all(not line or line.startswith(" ") for line in after.splitlines()), "Examples: must be the last section"
    assert 2 <= len(_example_lines(name)) <= 5


@pytest.mark.parametrize("name", NAMES)
def test_examples_use_real_flags(name):
    module = importlib.import_module(f"toolboxcli.{package_for(name)}.cli")
    for line in _example_lines(name):
        argv = shlex.split(line, comments=True)
        assert argv[0] == name, line
        try:
            module.build_parser().parse_args(argv[1:])
        except SystemExit:
            pytest.fail(f"{name}: example does not parse: {line}")


def _squash(text: str) -> str:
    """Whitespace removed, so rich's wrapping to the terminal width can't matter."""
    return re.sub(r"\s+", "", text)


@pytest.mark.parametrize("name", NAMES)
def test_toolbox_name_prints_examples(name, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["toolbox", name])
    toolbox_cli.main()
    out = _squash(capsys.readouterr().out)
    assert _squash(dict(SCRIPTS)[name]) in out
    assert "Examples:" in out
    for line in _example_lines(name):
        assert _squash(line.split("#")[0]) in out
    assert _squash(f"Full options: {name} --help") in out


def test_unknown_name_suggests_close_match(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["toolbox", "compresvid"])
    with pytest.raises(SystemExit) as exit_info:
        toolbox_cli.main()
    assert exit_info.value.code == 2
    assert "compressvid" in capsys.readouterr().err
