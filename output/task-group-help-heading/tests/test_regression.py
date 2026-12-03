import click
from click.testing import CliRunner


def test_default_help_and_hidden_dispatch_unchanged():
    @click.group()
    def cli():
        pass

    @cli.command("z-last")
    def z():
        pass

    @cli.command("a-first")
    def a():
        pass

    @cli.command(hidden=True)
    def secret():
        click.echo("ran")

    runner = CliRunner()
    help_text = runner.invoke(cli, ["--help"]).output
    assert "Commands:" in help_text
    assert help_text.index("a-first") < help_text.index("z-last")
    assert "secret" not in help_text
    assert runner.invoke(cli, ["secret"]).output == "ran\n"
