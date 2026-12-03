import os
from pathlib import Path

import click
from click.testing import CliRunner


def test_expands_before_existence_resolution_and_coercion(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    document = tmp_path / "docs" / "readme.txt"
    document.parent.mkdir()
    document.write_text("contents", encoding="utf-8")

    @click.command()
    @click.argument("path", type=click.Path(exists=True, dir_okay=False, resolve_path=True,
                                           path_type=Path, expand_user=True))
    def cli(path):
        assert isinstance(path, Path)
        click.echo(str(path))

    result = CliRunner().invoke(cli, ["~/docs/readme.txt"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == str(document.resolve())
    assert CliRunner().invoke(cli, ["~/missing"]).exit_code == 2


def test_handles_pathlike_and_dash(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    converter = click.Path(allow_dash=True, path_type=Path, expand_user=True)
    assert converter(Path("~/output")) == tmp_path / "output"
    assert converter("-") == Path("-")
    assert os.path.expanduser("~") == str(tmp_path)
