import os

import click
from click.testing import CliRunner


def test_default_whitespace_and_path_delimiters():
    @click.command()
    @click.option("--names", envvar="NAMES", multiple=True)
    @click.option("--paths", envvar="PATHS", multiple=True, type=click.Path())
    def cli(names, paths):
        click.echo(repr((names, paths)))

    runner = CliRunner()
    env = {"NAMES": "one  two", "PATHS": os.pathsep.join(["with space", "elsewhere"])}
    assert runner.invoke(cli, env=env).output == "(('one', 'two'), ('with space', 'elsewhere'))\n"
    assert runner.invoke(cli, ["--names", "explicit"], env=env).output == (
        "(('explicit',), ('with space', 'elsewhere'))\n"
    )
