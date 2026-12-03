from importlib.metadata import version

import click
from click.testing import CliRunner


def test_eager_version_bypasses_required_argument_and_callback():
    calls = []

    @click.command(add_version_option=True)
    @click.argument("name")
    def cli(name):
        calls.append(name)

    result = CliRunner().invoke(cli, ["--version"])
    assert result.exit_code == 0, result.output
    assert result.output == f"Click {version('click')}\n"
    assert calls == []
    assert "--version" in CliRunner().invoke(cli, ["--help"]).output
    assert CliRunner().invoke(cli, ["Ada"]).exit_code == 0
    assert calls == ["Ada"]


def test_group_setting_is_independent_of_child_commands():
    @click.group(add_version_option=True)
    def cli():
        raise AssertionError("group callback should be skipped for its own --version")

    @cli.command()
    def child():
        pass

    runner = CliRunner()
    assert runner.invoke(cli, ["--version"]).output == f"Click {version('click')}\n"
    with click.Context(cli, info_name="cli") as ctx:
        assert "--version" not in child.get_help(click.Context(child, parent=ctx))


def test_application_version_decorator_takes_precedence():
    @click.command(add_version_option=True)
    @click.version_option("2.0")
    def cli():
        pass

    result = CliRunner().invoke(cli, ["--version"], prog_name="demo")
    assert result.exit_code == 0, result.output
    assert result.output == "demo, version 2.0\n"


def test_configured_help_option_takes_precedence():
    @click.command(add_version_option=True, context_settings={"help_option_names": ["--version"]})
    def cli():
        pass

    result = CliRunner().invoke(cli, ["--version"])
    assert result.exit_code == 0, result.output
    assert result.output.startswith("Usage:")
