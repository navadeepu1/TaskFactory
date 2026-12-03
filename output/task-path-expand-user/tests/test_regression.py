from pathlib import Path

import click
from click.testing import CliRunner


def test_default_keeps_tilde_and_honors_path_type(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert click.Path(path_type=Path)("~/literal") == Path("~/literal")


def test_dash_keeps_existing_stream_sentinel():
    @click.command()
    @click.argument("path", type=click.Path(exists=True, allow_dash=True))
    def cli(path):
        click.echo(path)

    result = CliRunner().invoke(cli, ["-"])
    assert result.exit_code == 0, result.output
    assert result.output == "-\n"
