import io

import click
from click.testing import CliRunner


def test_plain_echo_keeps_existing_routing_and_newline_control():
    target = io.StringIO()

    @click.command()
    def cli():
        click.echo("stdout", nl=False)
        click.echo("stderr", err=True)
        click.echo("explicit", file=target, err=True)

    result = CliRunner().invoke(cli)
    assert result.exit_code == 0, result.exception
    assert result.stdout == "stdout"
    assert result.stderr == "stderr\n"
    assert target.getvalue() == "explicit\n"
