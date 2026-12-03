import click
from click.testing import CliRunner


def test_ordinary_commands_keep_their_defaults():
    @click.command()
    @click.option("--name", default="World")
    def greet(name):
        click.echo(f"Hello, {name}!")

    runner = CliRunner()
    assert runner.invoke(greet).output == "Hello, World!\n"
    assert runner.invoke(greet, ["--name", "Alice"]).output == "Hello, Alice!\n"
    assert runner.invoke(greet, ["--version"]).exit_code == 2


def test_explicit_version_and_custom_help():
    @click.command(context_settings={"help_option_names": ["-h", "--help"]})
    @click.version_option("4.2")
    def cli():
        pass

    runner = CliRunner()
    assert runner.invoke(cli, ["--version"], prog_name="tool").output == "tool, version 4.2\n"
    text = runner.invoke(cli, ["-h"]).output
    assert "-h, --help" in text
    assert "--version" in text
