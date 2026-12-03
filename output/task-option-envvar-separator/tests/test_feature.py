import click
import pytest
from click.testing import CliRunner


def test_literal_separator_preserves_whitespace_and_empty_values():
    @click.command()
    @click.option("--tag", envvar="TAGS", multiple=True, envvar_separator="::")
    def cli(tag):
        click.echo(repr(tag))

    runner = CliRunner()
    result = runner.invoke(cli, env={"TAGS": "a:: two words ::"})
    assert result.exit_code == 0, result.output
    assert result.output == "('a', ' two words ', '')\n"
    explicit = runner.invoke(cli, ["--tag", "one::two", "--tag", "three"], env={"TAGS": "ignored"})
    assert explicit.output == "('one::two', 'three')\n"


def test_repeated_tuples_and_fixed_arity_still_convert_types():
    @click.command()
    @click.option("--pair", envvar="PAIRS", nargs=2, type=int, multiple=True, envvar_separator=",")
    @click.option("--point", envvar="POINT", nargs=2, type=int, envvar_separator=":")
    def cli(pair, point):
        click.echo(repr((pair, point)))

    runner = CliRunner()
    result = runner.invoke(cli, env={"PAIRS": "1,2,3,4", "POINT": "5:6"})
    assert result.exit_code == 0, result.output
    assert result.output == "(((1, 2), (3, 4)), (5, 6))\n"
    bad = runner.invoke(cli, env={"PAIRS": "1,no", "POINT": "5:6"})
    assert bad.exit_code == 2


def test_scalar_remains_literal():
    @click.command()
    @click.option("--value", envvar="VALUE", envvar_separator=",")
    def cli(value):
        click.echo(value)

    assert CliRunner().invoke(cli, env={"VALUE": "one,two"}).output == "one,two\n"


@pytest.mark.parametrize("separator", ["", 4])
def test_invalid_separator_rejected(separator):
    with pytest.raises(ValueError, match="envvar_separator"):
        click.Option(["--item"], multiple=True, envvar_separator=separator)
