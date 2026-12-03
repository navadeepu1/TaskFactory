from click.testing import CliRunner
from examples.repo.repo import cli


def test_clone_flags_and_destination_unchanged():
    result = CliRunner().invoke(cli, ["clone", "--shallow", "--rev", "abc", "https://example.org/project"])
    assert result.exit_code == 0, result.output
    assert "to project" in result.stdout
    assert "Making shallow checkout" in result.stdout
    assert "Checking out revision abc" in result.stdout


def test_delete_keeps_existing_confirmation():
    result = CliRunner().invoke(cli, ["delete"], input="n\n")
    assert result.exit_code == 1
    assert "Aborted!" in result.output
    assert "Destroying repo" not in result.output
