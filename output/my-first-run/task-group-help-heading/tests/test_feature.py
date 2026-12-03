import click
from click.testing import CliRunner


def test_custom_group_heading_preserves_visibility_and_order():
    @click.group(commands_section_title="Available actions")
    def cli():
        pass

    @cli.command("z-last")
    def z():
        pass

    @cli.command(hidden=True)
    def hidden():
        pass

    @cli.command("a-first")
    def a():
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "Available actions:" in result.output
    assert "Commands:" not in result.output
    assert "hidden" not in result.output
    assert result.output.index("a-first") < result.output.index("z-last")


def test_nested_groups_do_not_inherit_custom_heading():
    @click.group(commands_section_title="Top level")
    def cli():
        pass

    @cli.group(commands_section_title="")
    def nested():
        pass

    @nested.command()
    def child():
        pass

    result = CliRunner().invoke(cli, ["nested", "--help"])
    assert result.exit_code == 0, result.output
    assert "Commands:" in result.output
    assert "Top level:" not in result.output


def test_no_visible_commands_means_no_heading():
    group = click.Group("tool", commands_section_title="Operations")
    group.add_command(click.Command("secret", hidden=True))
    result = CliRunner().invoke(group, ["--help"])
    assert result.exit_code == 0, result.output
    assert "Operations:" not in result.output
